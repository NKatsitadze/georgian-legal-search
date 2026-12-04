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
    ARTICLE_HEAD, CLOSING_START, COURT_NOTE, COURT_NOTE_VOID, COURT_WORDS, paren_balance, trailing_court_note, FOOTNOTE_LIKE, compact_numbers, is_footnote, HIERARCHY_HEAD, HIERARCHY_LEVELS, PENDING_END,
    REMOVED_PART, REPEALED_TITLE, REPEALED_WORDS, article_display, article_key, clean, parse_georgian_date,
)

BARE_LEVEL = re.compile(r"^(?:წიგნი|ნაწილი|კარი|თავი|ქვეთავი|განყოფილება)\s+[^\s.]+\.?$")
YELLOW = re.compile(r"background(?:-color)?\s*:\s*(?:#ffff00|yellow)", re.I)
BLOCK_TAGS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6"}


@dataclass
class Pending:
    text: list[str]
    effective_from: date | None = None
    raw_date: str = ""
    replaces_article: bool = False  # True when a whole article is restated in brackets
    closes_bracket: bool = False  # True for the one whose text ends with the "(ამოქმედდეს …)]" note


@dataclass
class Article:
    key: tuple[int, int]
    title: str
    hierarchy: list[str]
    status: str = "in_force"  # in_force | repealed | pending (new article not yet in force)
    paragraphs: list[str] = field(default_factory=list)
    removed_parts: list[str] = field(default_factory=list)
    amendment_refs: list[str] = field(default_factory=list)
    court_notes: list[str] = field(default_factory=list)  # Constitutional Court notes (not law text)
    pending: list[Pending] = field(default_factory=list)
    span_lines: list[str] = field(default_factory=list)  # everything from this heading to the next one
    sources: list[str] = field(default_factory=list)  # paths of its blocks in matsne's page (for the review page)
    other_lines: list[str] = field(default_factory=list)  # structure lines after it: chapter headings, chapter footnotes, closing
    annotations: list[dict] = field(default_factory=list)  # matsne's "#" links to related material (e.g. EU case law)
    has_table: bool = False
    heading_bracketed: bool = True  # False when matsne left out the "[" of a pending article


@dataclass
class ParsedDoc:
    meta: dict
    title_lines: list[str]
    articles: list[Article]
    closing_lines: list[str]
    anomalies: list[str]
    preamble_span: list[str]
    body_text: str  # all text of the document body, for the "nothing lost" check
    yellow_outside_pending: list[tuple[str, str]]  # (article, line)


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
        # the header field "ძალის დაკარგვის თარიღი 01/10/2010" (seen on the expired 1998 Criminal Procedure Code,
        # 31882); the bare phrase also occurs in law text (Constitution 30346), so match the label with its date
        "lost_force": bool(re.search(r"ძალის დაკარგვის თარიღი\s*\d\d/\d\d/\d{4}", t)),
    }


# --- blocks ----------------------------------------------------------------------------------------

ANNOTATION_XPATH = './/a[contains(@class,"urlWithAnnotation")]'
NOT_INLINE = BLOCK_TAGS | {"div", "table", "tbody", "thead", "tr", "td", "th", "ul", "ol", "br", "center"}


_EDGE_BREAK = re.compile(r"^[ \t\r]*\n[ \t\r\n]*|[ \t\r\n]*\n[ \t\r]*$")  # no &nbsp; (a real space)


def _mark_breaks(s: str) -> str:
    """Replace a source-code line break at the start or end of a text piece with MARK."""
    if not s.strip():
        return MARK if "\n" in s and "\xa0" not in s else s
    return _EDGE_BREAK.sub(MARK, s)


def _prepare(container) -> None:
    """Mark superscripts as ^n and line breaks as newlines, and empty matsne's "#" annotation links, in place.

    Annotation links (class urlWithAnnotation, shown as "#") point to related material such as EU case
    law. They are not law text: their "#" is removed here, and the link itself is kept as metadata.
    """
    for el in container.xpath(".//style|.//script"):  # CSS/JS inside the document area is not text
        el.drop_tree()
    # Source-code line breaks between styled pieces read as spaces even inside words ("№1 58 8"); real
    # spaces in this Word-made HTML are &nbsp;. Mark them as doubtful; spacing.py decides with the PDF.
    # The break can also start or end a piece of text: "<span>ა</span>\n) " is "ა)" in the PDF.
    for el in container.iter():
        if not isinstance(el.tag, str) or el.tag.lower() in NOT_INLINE:
            continue
        if el.tail:
            el.tail = _mark_breaks(el.tail)
        if el.text and (len(el) or el.text.strip()):
            el.text = _mark_breaks(el.text)
    for a in container.xpath(ANNOTATION_XPATH):
        for ch in list(a):
            a.remove(ch)
        a.text = ""
    for sup in container.iter("sup"):
        # (a line break before the digits is not a space: "<sup>…\n1</sup>", Civil Procedure 81¹; one after them
        # can be: "144<sup>3\n</sup>მუხლებით", Criminal Procedure 168¹, so it moves behind the superscript)
        raw = "".join(sup.itertext()).translate({0x200B: None}).rstrip(" \t\r\n")
        txt = raw.replace(MARK, "").strip()
        for ch in list(sup):
            sup.remove(ch)
        sup.text = f"^{txt}" if txt else ""
        if txt and raw.endswith(MARK):
            sup.tail = MARK + (sup.tail or "")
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
            for mark in ("data-heading", "data-closing"):  # keep the zone of the element it comes from
                if el.get(mark):
                    synthetic.set(mark, "1")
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
            # Only the table's own rows and cells (a nested table's rows would otherwise be read twice).
            # A row with a single cell is layout (structured markup wraps everything in one-cell tables):
            # read its content as paragraphs. A row with several cells is a data row.
            for row in child.xpath("./tr|./tbody/tr|./thead/tr|./tfoot/tr"):
                cells = row.xpath("./td|./th")
                if len(cells) == 1:
                    yield from _blocks(cells[0])
                elif cells:
                    yield row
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


def _cell_text(td) -> str:
    """A table cell's text: styled pieces joined directly (Word splits words and punctuation into separate
    spans), with a space only between paragraphs or line breaks inside the cell."""
    td = copy.deepcopy(td)
    for node in td.iter():
        if node is not td and isinstance(node.tag, str) and node.tag.lower() in NOT_INLINE:
            node.tail = " " + (node.tail or "")
    return " ".join("".join(td.itertext()).split("\n"))


def _block_lines(el, fix=_no_marks) -> list[str]:
    if el.tag == "tr":
        cells = [clean(fix(clean(_cell_text(td)))) for td in el if isinstance(td.tag, str)]
        line = " | ".join(c for c in cells if c)
        return [line] if line else []
    # <br> breaks appear mid-sentence (even inside footnotes), so join the block into one string,
    # then split it again only where a complete amendment footnote starts.
    text = clean(fix(clean(" ".join(x for x in "".join(el.itertext()).split("\n")))))
    if not text:
        return []
    pieces = re.split(r"(?=საქართველოს\s+(?:საკონსტიტუციო\s+სასამართლოს\s+)?\d{4}\s*წლის\s)", text)
    out: list[str] = []  # raw pieces, cleaned at the end
    for raw in pieces:
        if not clean(raw):
            continue
        if out and not is_footnote(clean(raw)):
            # a law mentioned inside ordinary text: rejoin exactly as split. (Joining with a space turned
            # "„საქართველოს 2012 წლის … ბიუჯეტის შესახებ“" into "„ საქართველოს …", State Pensions 22.)
            out[-1] += raw
        else:
            out.append(raw)
    return [clean(x) for x in out]


def _is_heading(el) -> bool:
    return bool(el.xpath('.//a[contains(@class,"oldStyleDocumentPart")]') or el.get("data-heading")
                or el.xpath(".//*[@data-heading]"))


def _is_closing(el) -> bool:
    return bool(el.get("data-closing") or el.xpath(".//*[@data-closing]"))


def _yellow_counts(el) -> tuple[int, int]:
    """(highlighted letters, all letters) in a block. Counted by letters, not elements: a superscript like
    "²²" can sit outside the highlight, and a highlight can cover just a final "." (Admin Offences 129¹)."""
    def is_yellow(node):
        while node is not None and node is not el.getparent():
            if isinstance(node.tag, str) and YELLOW.search(node.get("style") or ""):
                return True
            node = node.getparent()
        return False

    total = yellow = 0
    for node in el.iter():
        if not isinstance(node.tag, str):
            continue
        for text, owner in ((node.text, node), (node.tail if node is not el else None, node.getparent())):
            n = sum(ch.isalpha() for ch in (text or ""))
            total += n
            if n and is_yellow(owner):
                yellow += n
    return yellow, total


def _all_yellow(el) -> bool:
    yellow, total = _yellow_counts(el)
    return total > 0 and yellow >= 0.9 * total


def _has_yellow(el) -> bool:
    """True if any letters of the block are highlighted."""
    return _yellow_counts(el)[0] > 0


# --- main parser -------------------------------------------------------------------------------------

def parse_old_style(raw_html: str, matsne_id: int, spacing: PdfSpacing | None = None) -> ParsedDoc:
    """`spacing` (from the PDF of the same version) decides doubtful spaces; without it they stay spaces."""
    space_stats: Counter = Counter()

    def fix(s: str) -> str:
        return resolve(s, spacing, space_stats) if spacing is not None else _no_marks(s)

    meta = read_meta(raw_html, matsne_id)
    doc = lxml.html.fromstring(raw_html)
    # Old style: headings are <a class="oldStyleDocumentPart">. Structured (newer laws): every unit has an
    # anchor <a name="DOCUMENT:1;CHAPTER:1;ARTICLE:1;"> with a "…_Title" and a "…_Content" table.
    anchors = doc.xpath('//a[contains(@class,"oldStyleDocumentPart")]') or doc.xpath("//a[starts-with(@name,'DOCUMENT:')]")
    if not anchors:
        raise ValueError("no headings found: neither old-style nor structured markup")
    container = anchors[0]
    while sum(1 for a in anchors if container in a.iterancestors() or a is container) < len(anchors):
        container = container.getparent()
    for table in container.xpath(".//table[substring(@id, string-length(@id) - 5) = '_Title']"):
        for el in table.iter():
            if isinstance(el.tag, str):
                el.set("data-heading", "1")  # structured markup: a title table is a heading
    for table in container.xpath(".//table[contains(@id,';FOOTER:')]"):
        for el in table.iter():
            if isinstance(el.tag, str):
                el.set("data-closing", "1")  # the signature block
    tree = container.getroottree()
    for el in container.iter():  # remember where each element sits in matsne's page, before any changes
        if isinstance(el.tag, str):
            el.set("data-src", tree.getpath(el))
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
    open_group: list[tuple[Pending, Article]] = []  # earlier articles in the same open bracket
    seen_structure = False
    in_closing = False
    yellow_outside: list[tuple[str, str]] = []
    unanchored_headings: list[str] = []
    chapter_annotations: list[dict] = []
    awaiting_title = False
    unnamed_levels: set[float] = set()
    missing_open_bracket: list[str] = []

    def to_tail(line: str) -> None:
        """File a structure line (not article text) after the last article, or in the preamble."""
        if articles:
            articles[-1].span_lines.append(line)
            articles[-1].other_lines.append(line)
        else:
            preamble_span.append(line)

    def own(article: Article | None, block) -> None:
        """Record the block as part of the article's source in matsne's page."""
        if article is None:
            return
        srcs = [block.get("data-src")] if block.get("data-src") else [
            c.get("data-src") for c in block if isinstance(c.tag, str) and c.get("data-src")]
        for src in srcs:
            if src and src not in article.sources:
                article.sources.append(src)

    for block in _blocks(container):
        all_lines = _block_lines(block, fix)
        if not all_lines:
            continue
        yellow = _has_yellow(block)
        notes = [_annotation(a) for a in block.xpath(ANNOTATION_XPATH)]

        # A heading link can share its paragraph with the article's text, separated by line breaks (Admin
        # Offences Art. 179¹⁰–179¹², version 643): the heading and the text are then handled as two parts.
        for part, lines in enumerate(_split_heading(block, all_lines, fix)):
            text = clean(" ".join(lines))
            anchored = _is_heading(block) and part == 0  # the text after a heading link is never a heading
            # Some headings have no heading link (Labor Code Art. 75 and 76), so a short block that reads
            # exactly like an article or chapter heading counts as one too.
            # A "zogadinacilixml" paragraph is a section heading without a level word ("სამოქალაქო საპროცესო კოდექსის
            # გარდამავალი და დასკვნითი დებულებანი", Civil Procedure, before Art. 433).
            looks_like_heading = part == 0 and len(text) < 300 and bool(
                ARTICLE_HEAD.match(text) or HIERARCHY_HEAD.match(text) or "zogadinacilixml" in (block.get("class") or ""))
            # Inside an open bracket only an article heading counts: one bracket can hold several new articles
            # ("[მუხლი 103³ … მუხლი 103⁴ … (ამოქმედდეს …)]", Admin Offences Code).
            # A footnote is never a heading, even inside a heading table (structured laws put the amendment
            # footnote of a chapter title there: Personal Data, Entrepreneurs).
            if (anchored or looks_like_heading) and not in_closing and (pending is None or ARTICLE_HEAD.match(text)) \
                    and not is_footnote(text):
                if not anchored:
                    unanchored_headings.append(text[:80])
                m = ARTICLE_HEAD.match(text)
                if m:
                    seen_structure = True
                    awaiting_title = False
                    key = article_key(m.group(1), m.group(2))
                    title = (m.group(3) or "").strip()
                    hier = [h for _, h in hierarchy]
                    # Article restated / added in brackets: not in force yet. matsne sometimes leaves out the
                    # opening "[" (Admin Offences Art. 165²²: highlighted, ends "(ამოქმედდეს 2030 …)]"), so a fully
                    # highlighted heading opens a pending block too; if no closing date follows, it's an anomaly.
                    inside_open_bracket = pending is not None
                    if not text.startswith("[") and not inside_open_bracket and yellow and _all_yellow(block):
                        missing_open_bracket.append(text[:80])
                    if text.startswith("[") or inside_open_bracket or (yellow and _all_yellow(block)):
                        if inside_open_bracket:  # the previous article in this bracket gets its date at the close
                            open_group.append((pending, pending_target))
                        pending = Pending(text=[text.lstrip("[ ")], replaces_article=key in by_key)
                        if key in by_key:
                            pending_target = by_key[key]
                        else:
                            art = Article(key, title, hier, status="pending", heading_bracketed=text.startswith("["))
                            articles.append(art)
                            by_key[key] = art
                            pending_target = art
                        current = pending_target
                        current.span_lines.append(text)
                        own(current, block)
                        pending = _maybe_close(pending, text, pending_target, anomalies, open_group)
                        continue
                    if key in by_key:
                        anomalies.append(f"duplicate article heading {key}: {text[:80]}")
                    current = Article(key, title, hier)
                    if REPEALED_TITLE.match(title):
                        current.status = "repealed"
                    articles.append(current)
                    by_key[key] = current
                    current.span_lines.append(text)
                    own(current, block)
                    continue
                h = HIERARCHY_HEAD.match(text)
                if h:
                    seen_structure = True
                    level = HIERARCHY_LEVELS[h.group(1)]
                    # Unnamed headings (no level word) end when a named heading skips a level below them:
                    # "შესავალი დებულებანი" under Book 1 ends at "კარი პირველი" (Civil Code), but "I. ზოგადი
                    # ნაწილი" under "კარი II" continues across the chapters "თავი II–IV" (Admin Offences Code).
                    hierarchy = [x for x in hierarchy if x[0] < level and not (x[0] in unnamed_levels and x[0] < level - 0.5)]
                    hierarchy.append((level, text))
                    # "წიგნი პირველი" / "კარი I" with its title in the next heading (Civil Code)
                    awaiting_title = bool(BARE_LEVEL.match(text))
                    # A chapter heading is part of the text between two article headings, so it goes into
                    # the previous article's span (the PDF reader cuts spans the same way).
                    to_tail(text)
                    current = None
                    continue
                # A section of the whole code ("zogadinacilixml": "ზოგადი ნაწილი", "კერძო ნაწილი" in the Criminal and
                # Criminal Procedure Codes, "… გარდამავალი და დასკვნითი დებულებანი" in Civil Procedure) sits above its
                # books and chapters.
                if "zogadinacilixml" in (block.get("class") or ""):
                    if not seen_structure:
                        preamble_span.append(text)
                    else:
                        to_tail(text)
                    seen_structure = True
                    hierarchy = [(-1, text)]
                    current = None
                    continue
                if not seen_structure:
                    title_lines.append(text)
                    preamble_span.append(text)
                    continue
                if text.lstrip("[ ").startswith("მუხლი"):
                    anomalies.append(f"article-like heading not understood: {text[:100]}")
                    to_tail(text)
                    continue
                if awaiting_title and hierarchy:  # the title of the bare level heading just above
                    level, head = hierarchy[-1]
                    hierarchy[-1] = (level, f"{head}. {text}")
                    awaiting_title = False
                    to_tail(text)
                    current = None
                    continue
                # A heading without a level word ("I. ზოგადი დებულებანი", "შესავალი დებულებანი"): one level
                # below the heading above it; consecutive ones ("I.", "II.") are siblings.
                if hierarchy and hierarchy[-1][0] in unnamed_levels:
                    level = hierarchy[-1][0]
                else:
                    level = (hierarchy[-1][0] if hierarchy else 0) + 0.5
                unnamed_levels.add(level)
                hierarchy = [x for x in hierarchy if x[0] < level] + [(level, text)]
                to_tail(text)
                current = None
                continue

            cls = block.get("class") or ""
            # A bare heading ("თავი XXXV") can also get its title from a centered paragraph ("კიბერდანაშაული") or
            # a chapter-styled one without a link ("კარი მეხუთე" + "(ამოღებულია)"): Criminal Code.
            centered = block.get("align") == "center" or re.search(r"text-align:\s*center", block.get("style") or "")
            title_like = "sataurixml" in cls or (awaiting_title and (centered or cls in ("tavixml", "karixml")))
            if (current is None and hierarchy and title_like and not in_closing and pending is None
                    and not is_footnote(text)):
                awaiting_title = False
                # the title of the chapter heading just above it ("თავი I" + "ზოგადი დებულებანი")
                level, head = hierarchy[-1]
                hierarchy[-1] = (level, f"{head}. {text}" if not head.endswith(".") else f"{head} {text}")
                to_tail(text)
                continue

            if _is_closing(block) and articles:
                in_closing = True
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
                    (pending_target.span_lines if pending_target else preamble_span).append(line)
                    own(pending_target, block)
                    if pending.text and pending_target and is_footnote(line) and not PENDING_END.search(line):
                        pending_target.amendment_refs.append(compact_numbers(line))  # footnote inside future text
                        continue
                    pending.text.append(line.lstrip("[ ") if not pending.text else line)
                    pending = _maybe_close(pending, line, pending_target, anomalies, open_group)
                    continue
                if yellow and not is_footnote(line):  # a highlighted footnote is still just a footnote
                    yellow_outside.append((article_display(current.key) if current else "-", line))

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
                own(current, block)
                if block.tag == "tr":
                    current.has_table = True
                # a court note and its citation on one line: "(ძალადაკარგულად იქნა ცნობილი …) - საქართველოს
                # საკონსტიტუციო სასამართლოს 2021 წლის … ვებგვერდი, 19.07.2021წ." (Criminal Code 171)
                both = re.match(r"^(.*\)\s*[-–])\s*(საქართველ.*)$", line)
                if (both and is_footnote(both.group(2))
                        and (COURT_NOTE.search(both.group(1)) or COURT_NOTE_VOID.search(both.group(1))
                             or COURT_WORDS.search(both.group(1)))):
                    current.amendment_refs.append(compact_numbers(both.group(2)))
                    line = both.group(1)
                if is_footnote(line):
                    current.amendment_refs.append(compact_numbers(line))
                elif REMOVED_PART.match(line):
                    current.removed_parts.append(line)
                else:
                    if FOOTNOTE_LIKE.search(line):
                        anomalies.append(f"footnote-like line kept as text in {current.key}: {line[:100]}")
                    note = COURT_NOTE.search(line) or COURT_NOTE_VOID.search(line)
                    if note:
                        current.court_notes.append(note.group(1).strip())
                        line = line[:note.start()].rstrip()
                    elif trailing := trailing_court_note(line):
                        line, text_of_note = trailing
                        current.court_notes.append(text_of_note)
                    elif paren_balance(line) < 0 and re.search(r"\)\s*[-–]?\s*$", line):
                        # the end of a note that opened paragraphs earlier ("(ძალადაკარგულად იქნა ცნობილი:" … ") -")
                        depth = paren_balance(line)
                        for j in range(len(current.paragraphs) - 1, max(-1, len(current.paragraphs) - 21), -1):
                            depth += paren_balance(current.paragraphs[j])
                            if depth == 0:
                                parts = current.paragraphs[j:] + [line]
                                if parts[0].startswith("(") and COURT_WORDS.search(" ".join(parts)):
                                    text_of_note = "\n".join(parts)
                                    text_of_note = re.sub(r"\)\s*[-–]?\s*$", "", text_of_note[1:]).strip()
                                    current.court_notes.append(text_of_note)
                                    del current.paragraphs[j:]
                                    line = ""
                                break
                    if line:
                        current.paragraphs.append(line)

        # Annotation links belong to the article this block ends in: a link in an article's heading paragraph
        # ("მუხლი 38. … #", Criminal Procedure Code) belongs to that new article, not to the one before it.
        if notes and current is not None:
            current.annotations.extend(notes)
        elif notes and hierarchy:  # in a chapter's title ("თავი IV … #", Civil Procedure): the chapter's own links
            chapter_annotations += [{"chapter": hierarchy[-1][1], **n} for n in notes]
        elif notes:
            anomalies.append(f"annotation link outside any article: {notes[0]['url']}")

    if pending is not None:
        anomalies.append(f"pending block never closed in {pending_target.key if pending_target else None}")

    meta["unanchored_headings"] = unanchored_headings
    if chapter_annotations:
        meta["chapter_annotations"] = chapter_annotations
    meta["doubtful_spaces"] = dict(space_stats)
    meta["pending_without_open_bracket"] = missing_open_bracket
    return ParsedDoc(meta, title_lines, articles, closing, anomalies, preamble_span, body_text, yellow_outside)



def _annotation(a) -> dict:
    """An annotation link as {label, url}. matsne sometimes swaps the two (label "http://hudoc…", link text a case
    name: Criminal Procedure 15, Constitution 11) or leaves out the scheme ("hudoc.echr.coe.int/eng?i=001-76307")."""
    label = clean(a.get("data-annotation") or "")
    url = (a.get("href") or a.get("data-url") or "").strip()
    if not re.match(r"https?://", url) and re.match(r"https?://\S+$", label):
        label, url = clean(url), label
    if re.match(r"(?:www\.)?[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}/\S*$", url):
        url = "https://" + url
    return {"label": label, "url": url}


def _split_heading(block, lines: list[str], fix) -> list[list[str]]:
    """[[heading], text lines] when one paragraph holds an article's heading link and, after line breaks, its
    text (Admin Offences Art. 179¹⁰–179¹², version 643, a future text: "[მუხლი 179¹⁰. …<br>1. …<br>…
    (ამოქმედდეს …)]"); otherwise [lines]. The text after the link is split at its line breaks, like the separate
    paragraphs of an ordinary article. Only splits when heading + text reproduce the block's text exactly."""
    anchors = block.xpath('.//a[contains(@class,"oldStyleDocumentPart")]')
    if len(anchors) != 1:
        return [lines]
    # Cheap test first, on the raw text: most heading blocks hold nothing but the link. (`fix` keeps statistics,
    # so it must not run again on ordinary headings.) Only article headings are split, never chapter headings.
    squash = lambda x: re.sub(r"\s+", "", x)
    raw_block, raw_head = squash("".join(block.itertext())), squash("".join(anchors[0].itertext()))
    if raw_block == raw_head or not raw_block.startswith(raw_head) or not ARTICLE_HEAD.match(lines[0]):
        return [lines]
    text = clean(" ".join(lines))
    probe = _block_lines(anchors[0])  # without `fix`: no statistics for blocks that are not split
    if len(probe) != 1 or not squash(text).startswith(squash(probe[0])) or len(squash(text)) <= len(squash(probe[0])):
        return [lines]
    head = _block_lines(anchors[0], fix)
    if len(head) != 1 or not text.startswith(head[0]):
        return [lines]
    body = copy.deepcopy(block)
    body.xpath('.//a[contains(@class,"oldStyleDocumentPart")]')[0].drop_tree()  # keeps the text after it
    rest = [r for r in (clean(fix(clean(x))) for x in "".join(body.itertext()).split("\n")) if r]
    # the text after the link must be real text: not just the heading's final "." outside the link (Art. 223),
    # nor only the closing "(ამოქმედდეს …)]" note (Art. 44²)
    if not rest or not re.search(r"[ა-ჰ]", PENDING_END.sub("", " ".join(rest))) \
            or squash(head[0] + "".join(rest)) != squash(text):
        return [lines]
    return [head, rest]


def _maybe_close(pending: Pending, line: str, target: Article | None, anomalies: list[str],
                 group: list[tuple[Pending, Article]]) -> Pending | None:
    m = PENDING_END.search(line)
    if not m:
        return pending
    pending.raw_date = m.group(0)
    pending.closes_bracket = True
    pending.effective_from = parse_georgian_date(m.group(1), m.group(2), m.group(3))
    if pending.effective_from is None:
        anomalies.append(f"unreadable pending date: {m.group(0)}")
    # drop the "(ამოქმედდეს …)]" note from the stored text
    pending.text[-1] = clean(PENDING_END.sub("", pending.text[-1]))
    if target is not None:
        target.pending.append(pending)
    for earlier, earlier_target in group:  # same bracket, same date
        earlier.effective_from, earlier.raw_date = pending.effective_from, pending.raw_date
        earlier_target.pending.append(earlier)
    group.clear()
    return None
