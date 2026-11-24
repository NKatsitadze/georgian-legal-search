"""Read a matsne consolidated-version HTML page into structured articles.

Every line of the document body ends up in exactly one place: a heading, an article's text, a removed
part, an amendment footnote, a pending (not yet in force) block, the title area or the closing
signature block. Lines that fit nowhere are reported as anomalies, never dropped silently.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from datetime import date

import lxml.html

from collections import Counter

from .spacing import MARK, PdfSpacing, resolve
from .textnorm import (
    ARTICLE_HEAD, CLOSING_START, FOOTNOTE_LIKE, compact_numbers, is_footnote, HIERARCHY_HEAD, HIERARCHY_LEVELS, PENDING_END,
    REMOVED_PART, REPEALED_WORDS, article_key, clean, parse_georgian_date,
)

YELLOW = re.compile(r"background(?:-color)?\s*:\s*(?:#ffff00|yellow)", re.I)
BLOCK_TAGS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6"}


@dataclass
class Pending:
    text: list[str]
    effective_from: date | None = None
    raw_date: str = ""
    replaces_article: bool = False  # True when a whole article is restated in brackets


@dataclass
class Article:
    key: tuple[int, int]
    title: str
    hierarchy: list[str]
    status: str = "in_force"  # in_force | repealed | pending (new article not yet in force)
    paragraphs: list[str] = field(default_factory=list)
    removed_parts: list[str] = field(default_factory=list)
    amendment_refs: list[str] = field(default_factory=list)
    pending: list[Pending] = field(default_factory=list)
    span_lines: list[str] = field(default_factory=list)  # everything from this heading to the next one
    other_lines: list[str] = field(default_factory=list)  # structure lines after it: chapter headings, chapter footnotes, closing
    annotations: list[dict] = field(default_factory=list)  # matsne's "#" links to related material (e.g. EU case law)
    has_table: bool = False


@dataclass
class ParsedDoc:
    meta: dict
    title_lines: list[str]
    articles: list[Article]
    closing_lines: list[str]
    anomalies: list[str]
    preamble_span: list[str]
    body_text: str  # all text of the document body, for the "nothing lost" check
    yellow_outside_pending: int


# --- page metadata -------------------------------------------------------------------------------

def read_meta(raw_html: str, matsne_id: int) -> dict:
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", raw_html, flags=re.S)
    t = clean(re.sub(r"\s+", " ", lxml.html.fromstring(t).text_content()))

    def after(label: str) -> str:
        m = re.search(re.escape(label) + r"\s*(.+?)\s{0,3}(?=დოკუმენტის|მიღების|გამოქვეყნების|სარეგისტრაციო|კონსოლიდირებული|$)", t)
        return m.group(1).strip() if m else ""

    pubs = re.search(r"კონსოლიდირებული პუბლიკაციები\s*((?:\d\d/\d\d/\d{4}\s*)+)", t)
    pub_dates = re.findall(r"\d\d/\d\d/\d{4}", pubs.group(1)) if pubs else []
    pdf = re.search(rf"/ka/document/download/{matsne_id}/(\d+)/ge/pdf", raw_html)
    return {
        "number": after("დოკუმენტის ნომერი"),
        "adopted": after("მიღების თარიღი")[:10],
        "doc_type": after("დოკუმენტის ტიპი"),
        "registration_code": after("სარეგისტრაციო კოდი")[:40].split(" ")[0],
        "version_label": (re.search(r"კონსოლიდირებული ვერსია \([^)]*\)", t) or [""])[0],
        "versions_count": len(pub_dates),
        "publication_date": pub_dates[0] if pub_dates else "",  # newest version = the one shown
        "publication_index": int(pdf.group(1)) if pdf else None,
        "pdf_path": pdf.group(0) if pdf else None,
        "lost_force": "ძალის დაკარგვის" in t,
    }


# --- blocks ----------------------------------------------------------------------------------------

ANNOTATION_XPATH = './/a[contains(@class,"urlWithAnnotation")]'
NOT_INLINE = BLOCK_TAGS | {"div", "table", "tbody", "thead", "tr", "td", "th", "ul", "ol", "br", "center"}


def _prepare(container) -> None:
    """Mark superscripts as ^n and line breaks as newlines, and empty matsne's "#" annotation links, in place.

    Annotation links (class urlWithAnnotation, shown as "#") point to related material such as EU case
    law. They are not law text: their "#" is removed here, and the link itself is kept as metadata.
    """
    for el in container.xpath(".//style|.//script"):  # CSS/JS inside the document area is not text
        el.drop_tree()
    # Source-code line breaks between styled pieces read as spaces even inside words ("№1 58 8"); real
    # spaces in this Word-made HTML are &nbsp;. Mark them as doubtful; spacing.py decides with the PDF.
    for el in container.iter():
        if not isinstance(el.tag, str) or el.tag.lower() in NOT_INLINE:
            continue
        if el.tail and not el.tail.strip() and "\n" in el.tail and "\xa0" not in el.tail:
            el.tail = MARK
        if len(el) and el.text and not el.text.strip() and "\n" in el.text and "\xa0" not in el.text:
            el.text = MARK
    for a in container.xpath(ANNOTATION_XPATH):
        for ch in list(a):
            a.remove(ch)
        a.text = ""
    for sup in container.iter("sup"):
        txt = "".join(sup.itertext()).strip().translate({0x200B: None})
        for ch in list(sup):
            sup.remove(ch)
        sup.text = f"^{txt}" if txt else ""
    for br in container.iter("br"):
        br.tail = "\n" + (br.tail or "")


def _is_blockish(el) -> bool:
    tag = el.tag.lower()
    return tag in BLOCK_TAGS or tag in {"div", "table", "ul", "ol"} or bool(el.xpath(".//p|.//div|.//table|.//li"))


def _blocks(el):
    """Yield leaf blocks (paragraphs, table rows, simple divs) in document order.

    Loose inline content sitting next to paragraphs (e.g. a footnote made of <i> pieces directly inside a
    <div> that also holds <p>s; seen in the Tax Code) is gathered into a synthetic <div>, so no text is
    skipped.
    """
    group: list = []
    loose_text = el.text if el.text and el.text.strip() else None

    def flush():
        nonlocal group, loose_text
        if group or loose_text:
            synthetic = lxml.html.Element("div")
            synthetic.text = loose_text
            for node in group:
                synthetic.append(copy.deepcopy(node))
            group, loose_text = [], None
            return synthetic
        return None

    for child in el:
        if not isinstance(child.tag, str):  # comment: keep only its tail text
            if child.tail and child.tail.strip():
                if group:
                    group[-1].tail = (group[-1].tail or "") + child.tail
                else:
                    loose_text = (loose_text or "") + child.tail
            continue
        if not _is_blockish(child):
            group.append(child)
            continue
        synthetic = flush()
        if synthetic is not None:
            yield synthetic
        tag = child.tag.lower()
        if tag in BLOCK_TAGS:
            yield child
        elif tag == "table":
            yield from child.iter("tr")
        elif tag == "div" and not child.xpath(".//p|.//div|.//table|.//li"):
            yield child
        else:
            yield from _blocks(child)
        if child.tail and child.tail.strip():
            loose_text = child.tail
    synthetic = flush()
    if synthetic is not None:
        yield synthetic


def _no_marks(s: str) -> str:
    return s.replace(MARK, " ")


def _block_lines(el, fix=_no_marks) -> list[str]:
    if el.tag == "tr":
        cells = [clean(fix(clean(" ".join(td.itertext())))) for td in el if isinstance(td.tag, str)]
        line = " | ".join(c for c in cells if c)
        return [line] if line else []
    # <br> breaks appear mid-sentence (even inside footnotes), so join the block into one string,
    # then split it again only where a complete amendment footnote starts.
    text = clean(fix(clean(" ".join(x for x in "".join(el.itertext()).split("\n")))))
    if not text:
        return []
    pieces = re.split(r"(?=საქართველოს\s+(?:საკონსტიტუციო\s+სასამართლოს\s+)?\d{4}\s*წლის\s)", text)
    out: list[str] = []
    for piece in (clean(p) for p in pieces):
        if not piece:
            continue
        if out and not is_footnote(piece):
            out[-1] = f"{out[-1]} {piece}"  # a law mentioned inside ordinary text: keep it joined
        else:
            out.append(piece)
    return out


def _is_heading(el) -> bool:
    return bool(el.xpath('.//a[contains(@class,"oldStyleDocumentPart")]'))


def _has_yellow(el) -> bool:
    return any(YELLOW.search(e.get("style") or "") for e in el.iter() if isinstance(e.tag, str))


# --- main parser -------------------------------------------------------------------------------------

def parse_old_style(raw_html: str, matsne_id: int, spacing: PdfSpacing | None = None) -> ParsedDoc:
    """`spacing` (from the PDF of the same version) decides doubtful spaces; without it they stay spaces."""
    space_stats: Counter = Counter()

    def fix(s: str) -> str:
        return resolve(s, spacing, space_stats) if spacing is not None else _no_marks(s)

    meta = read_meta(raw_html, matsne_id)
    doc = lxml.html.fromstring(raw_html)
    anchors = doc.xpath('//a[contains(@class,"oldStyleDocumentPart")]')
    if not anchors:
        raise ValueError("no oldStyleDocumentPart headings: not an old-style document")
    container = anchors[0]
    while len(container.xpath('.//a[contains(@class,"oldStyleDocumentPart")]')) < len(anchors):
        container = container.getparent()
    _prepare(container)
    body_text = "\n".join(clean(_no_marks(x)) for x in container.itertext())

    articles: list[Article] = []
    by_key: dict[tuple[int, int], Article] = {}
    hierarchy: list[tuple[int, str]] = []
    title_lines: list[str] = []
    closing: list[str] = []
    anomalies: list[str] = []
    preamble_span: list[str] = []
    current: Article | None = None
    pending: Pending | None = None
    pending_target: Article | None = None
    seen_structure = False
    in_closing = False
    yellow_outside = 0
    unanchored_headings: list[str] = []

    def to_tail(line: str) -> None:
        """File a structure line (not article text) after the last article, or in the preamble."""
        if articles:
            articles[-1].span_lines.append(line)
            articles[-1].other_lines.append(line)
        else:
            preamble_span.append(line)

    for block in _blocks(container):
        lines = _block_lines(block, fix)
        if not lines:
            continue
        yellow = _has_yellow(block)
        notes = [{"label": clean(a.get("data-annotation") or ""), "url": a.get("href") or a.get("data-url") or ""}
                 for a in block.xpath(ANNOTATION_XPATH)]
        if notes and current is not None:
            current.annotations.extend(notes)
        elif notes:
            anomalies.append(f"annotation link outside any article: {notes[0]['url']}")

        text = clean(" ".join(lines))
        anchored = _is_heading(block)
        # Some headings have no heading link (Labor Code Art. 75 and 76), so a short block that reads
        # exactly like an article or chapter heading counts as one too.
        looks_like_heading = len(text) < 300 and bool(ARTICLE_HEAD.match(text) or HIERARCHY_HEAD.match(text))
        if (anchored or looks_like_heading) and not in_closing and pending is None:
            if not anchored:
                unanchored_headings.append(text[:80])
            m = ARTICLE_HEAD.match(text)
            if m:
                seen_structure = True
                key = article_key(m.group(1), m.group(2))
                title = m.group(3).strip()
                hier = [h for _, h in hierarchy]
                if text.startswith("["):  # article restated / added in brackets: not in force yet
                    pending = Pending(text=[text.lstrip("[ ")], replaces_article=key in by_key)
                    if key in by_key:
                        pending_target = by_key[key]
                    else:
                        art = Article(key, title, hier, status="pending")
                        articles.append(art)
                        by_key[key] = art
                        pending_target = art
                    current = pending_target
                    current.span_lines.append(text)
                    pending = _maybe_close(pending, text, pending_target, anomalies)
                    continue
                if key in by_key:
                    anomalies.append(f"duplicate article heading {key}: {text[:80]}")
                current = Article(key, title, hier)
                if REPEALED_WORDS.search(title) and len(title) < 80:
                    current.status = "repealed"
                articles.append(current)
                by_key[key] = current
                current.span_lines.append(text)
                continue
            h = HIERARCHY_HEAD.match(text)
            if h:
                seen_structure = True
                level = HIERARCHY_LEVELS[h.group(1)]
                hierarchy = [x for x in hierarchy if x[0] < level] + [(level, text)]
                # A chapter heading is part of the text between two article headings, so it goes into
                # the previous article's span (the PDF reader cuts spans the same way).
                to_tail(text)
                current = None
                continue
            if not seen_structure:
                title_lines.append(text)
                preamble_span.append(text)
                continue
            anomalies.append(f"unrecognized heading: {text[:100]}")
            to_tail(text)
            continue

        cls = block.get("class") or ""
        if (current is None and hierarchy and "sataurixml" in cls and not in_closing and pending is None
                and not is_footnote(text)):
            # the title of the chapter heading just above it ("თავი I" + "ზოგადი დებულებანი")
            level, head = hierarchy[-1]
            hierarchy[-1] = (level, f"{head}. {text}" if not head.endswith(".") else f"{head} {text}")
            to_tail(text)
            continue

        for line in lines:
            if in_closing or (CLOSING_START.match(line) and articles):
                in_closing = True
                closing.append(line)
                to_tail(line)
                continue

            # pending blocks
            if pending is None and line.startswith("["):
                target = current
                if target is None:
                    anomalies.append(f"pending text outside any article: {line[:80]}")
                else:
                    pending = Pending(text=[])
                    pending_target = target
            if pending is not None:
                pending.text.append(line.lstrip("[ ") if not pending.text else line)
                (pending_target.span_lines if pending_target else preamble_span).append(line)
                pending = _maybe_close(pending, line, pending_target, anomalies)
                continue
            if yellow:
                yellow_outside += 1

            if current is None:
                if is_footnote(line):  # footnote under a chapter heading: belongs to the structure
                    to_tail(line)
                    continue
                if not seen_structure:
                    title_lines.append(line)
                    preamble_span.append(line)
                    continue
                anomalies.append(f"text outside any article: {line[:100]}")
                to_tail(line)
                continue

            current.span_lines.append(line)
            if block.tag == "tr":
                current.has_table = True
            if is_footnote(line):
                current.amendment_refs.append(compact_numbers(line))
            elif REMOVED_PART.match(line):
                current.removed_parts.append(line)
            else:
                if FOOTNOTE_LIKE.match(line):
                    anomalies.append(f"footnote-like line kept as text in {current.key}: {line[:100]}")
                current.paragraphs.append(line)

    if pending is not None:
        anomalies.append(f"pending block never closed in {pending_target.key if pending_target else None}")

    meta["unanchored_headings"] = unanchored_headings
    meta["doubtful_spaces"] = dict(space_stats)
    return ParsedDoc(meta, title_lines, articles, closing, anomalies, preamble_span, body_text, yellow_outside)


def _maybe_close(pending: Pending, line: str, target: Article | None, anomalies: list[str]) -> Pending | None:
    m = PENDING_END.search(line)
    if not m:
        return pending
    pending.raw_date = m.group(0)
    pending.effective_from = parse_georgian_date(m.group(1), m.group(2), m.group(3))
    if pending.effective_from is None:
        anomalies.append(f"unreadable pending date: {m.group(0)}")
    # drop the "(ამოქმედდეს …)]" note from the stored text
    pending.text[-1] = clean(PENDING_END.sub("", pending.text[-1]))
    if target is not None:
        target.pending.append(pending)
    return None
