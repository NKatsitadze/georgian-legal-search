"""The dataset quality checks from PLAN.md ("Quality checks"). Any failed automatic check blocks a release."""

from __future__ import annotations

import difflib
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field

from .laws import Law
from .parse_html import Article, ParsedDoc
from .parse_pdf import PdfDoc
from .textnorm import (COURT_WORDS, FOOTNOTE_LIKE, HIERARCHY_HEAD, REMOVED_LIKE, article_display, display_text,
                       letters_digits)


# Punctuation that occurs in Georgian legal text. Anything else (e.g. "#" from matsne's annotation
# links) fails the clean-characters check until it's understood.
ALLOWED_PUNCT = set(".,;:!?()„“”\"'«»-–—−/№%§*+=<>&_°…’‘|×")  # × appears in Tax Code formulas | set("⁰¹²³⁴⁵⁶⁷⁸⁹")


@dataclass
class Check:
    number: int
    name: str
    passed: bool | None  # None = manual check not done yet
    summary: str
    details: list[str] = field(default_factory=list)
    flagged: list[str] = field(default_factory=list)  # article numbers a person should look at (eye check)


def _diff_snippet(a: str, b: str, width: int = 40) -> str:
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            return f"{tag}: html «{a[max(0, i1 - width):i2 + width]}» / pdf «{b[max(0, j1 - width):j2 + width]}»"
    return ""


def _words(text: str) -> Counter:
    return Counter(w for w in (letters_digits(t) for t in re.split(r"[\s|]+", text)) if w)


def right_document(law: Law, doc: ParsedDoc, pdf_index: int) -> Check:
    m = doc.meta
    problems = []
    if m["number"] != law.number:
        problems.append(f"document number {m['number']!r} != expected {law.number!r}")
    if "საბოლოო" not in m["version_label"]:
        problems.append(f"not the final consolidated version: {m['version_label']!r}")
    if m["lost_force"]:
        problems.append("page shows a loss-of-force date")
    if not re.search(r"კანონი|კოდექსი", m["doc_type"]):
        problems.append(f"unexpected document type {m['doc_type']!r}")
    if m["publication_index"] != pdf_index:
        problems.append(f"HTML shows version {m['publication_index']}, PDF is version {pdf_index}")
    return Check(1, "Right document", not problems,
                 f"{m['doc_type']} №{m['number']}, version {m['publication_index']} of {m['versions_count']} "
                 f"({m['publication_date']})", problems)


def html_pdf_agree(doc: ParsedDoc, pdf: PdfDoc) -> Check:
    # A brand-new future article ("[მუხლი 44². …]") is its own record in the HTML reader, but the PDF
    # reader skips bracketed headings, so its lines stay in the previous article's span. Compare likewise.
    spans: dict[tuple[int, int], list[str]] = {}
    tables: set[tuple[int, int]] = set()
    last = None
    for a in doc.articles:
        # (an unbracketed pending heading is read as an ordinary heading by the PDF reader too)
        if a.status == "pending" and a.heading_bracketed and last is not None:
            spans[last].extend(a.span_lines)
        else:
            spans[a.key] = list(a.span_lines)
            last = a.key
        if a.has_table:
            tables.add(last)
    html_keys = list(spans)
    problems = []
    if html_keys != pdf.order:
        only_h = sorted(set(html_keys) - set(pdf.order))
        only_p = sorted(set(pdf.order) - set(html_keys))
        problems.append(f"article lists differ: only in HTML {only_h[:20]}, only in PDF {only_p[:20]}")
    if pdf.duplicates:
        problems.append(f"PDF repeats article headings: {pdf.duplicates[:20]}")
    pre = doc.preamble_span
    if len(pre) > 1 and pre[0] in pre[1:]:  # matsne's page title above the document (Tax Code); not in the PDF
        pre = pre[1:]
    if letters_digits(" ".join(pre)) != letters_digits(" ".join(pdf.preamble)):
        problems.append(f"text before the first article differs: html {pre[:4]} / pdf {pdf.preamble[:4]}")
    mismatched, table_order, sup_order = 0, [], []
    for key, lines in spans.items():
        x, y = letters_digits(" ".join(lines)), letters_digits(" ".join(pdf.spans.get(key, [])))
        if x == y:
            continue
        # In tables the PDF reads wrapped cells in a different order than the HTML's row by row, and glues
        # words of neighboring cells. There, require exactly the same characters (each letter and digit the
        # same number of times) instead of the same order. Tables are also in the eye-check sample.
        # (superscript markers "^" are left out: the PDF reader misses raised digits inside table cells, e.g. სმ³)
        if key in tables and Counter(x.replace("^", "")) == Counter(y.replace("^", "")):
            table_order.append(article_display(key))
            continue
        # The PDF reader places some small raised digits wrongly (on footnote-dense pages and page breaks).
        # Accept a difference only if the letters are identical and the same digits occur the same number
        # of times, just in another order; such articles go into the eye-check sample.
        if (re.sub(r"[\d^]", "", x) == re.sub(r"[\d^]", "", y)
                and Counter(c for c in x if c.isdigit()) == Counter(c for c in y if c.isdigit())):
            sup_order.append(article_display(key))
            continue
        mismatched += 1
        problems.append(f"Art. {article_display(key)}: {_diff_snippet(x, y)}")
    info = [f"tables with the same characters in a different reading order (allowed): {table_order}"] if table_order else []
    if sup_order:
        info.append(f"same letters and digits, superscript placement differs in the PDF (allowed, added to the eye "
                    f"check): {sup_order}")
    return Check(2, "HTML and PDF copies agree", not problems,
                 f"{len(doc.articles)} articles in HTML, {len(pdf.order)} in PDF; {mismatched} with different text "
                 f"(PDF: {pdf.pages} pages, {pdf.dropped_page_break_repeats} page-break repeats removed)", problems + info,
                 flagged=sup_order + table_order)


def numbering(doc: ParsedDoc) -> Check:
    keys = [a.key for a in doc.articles]
    problems = []
    dup = [k for k, n in Counter(keys).items() if n > 1]
    if dup:
        problems.append(f"duplicate articles: {dup}")
    bases = sorted({k[0] for k in keys})
    missing = sorted(set(range(1, bases[-1] + 1)) - set(bases)) if bases else []
    if missing:
        problems.append(f"missing article numbers: {missing}")
    for b in bases:
        sups = sorted(k[1] for k in keys if k[0] == b and k[1])
        if sups and sups != list(range(1, len(sups) + 1)):
            problems.append(f"Art. {b}: inserted articles not consecutive: {sups}")
    out_of_order = [article_display(k) for prev, k in zip(keys, keys[1:]) if k < prev]
    info = [f"placed out of numeric order in the document (allowed): {out_of_order}"] if out_of_order else []
    return Check(3, "No gaps in numbering", not problems,
                 f"articles 1–{bases[-1] if bases else 0}, {sum(1 for k in keys if k[1])} inserted (superscript)",
                 problems + info)


def nothing_lost(doc: ParsedDoc) -> Check:
    problems = []
    filed = " ".join(doc.preamble_span) + " " + " ".join(" ".join(a.span_lines) for a in doc.articles)
    # ("^" superscript markers are left out: they are normalized on purpose, e.g. "165^1^2" -> "165^12")
    if Counter(letters_digits(doc.body_text).replace("^", "")) != Counter(letters_digits(filed).replace("^", "")):
        problems.append("document body and the filed lines contain different characters")
    for a in doc.articles:
        parts = a.paragraphs + a.removed_parts + a.amendment_refs + a.court_notes + a.other_lines
        parts += [t for p in a.pending for t in p.text] + [p.raw_date for p in a.pending if p.closes_bracket]
        if a.status != "pending":
            parts.append(a.span_lines[0])  # the heading
        if Counter(letters_digits(" ".join(parts))) != Counter(letters_digits(" ".join(a.span_lines))):
            problems.append(f"Art. {article_display(a.key)}: some lines were not filed in any field")
    problems += [f"anomaly: {x}" for x in doc.anomalies]
    return Check(4, "Nothing lost", not problems,
                 f"{len(doc.body_text):,} characters in the body; every line filed in one field; "
                 f"{len(doc.anomalies)} anomalies", problems)


# --- Pattern checks over the article records (added 2026-12-01). The HTML-vs-PDF comparison can't see a
# mistake both matsne copies share; these look for the shapes such mistakes take. Measured on the 7 laws
# of v1 (3,297 articles): the two failure rules hit nothing; the two flag rules hit 12 and 1 articles, and
# the 12 led to 3 real bugs (Constitutional Court notes left in Civil Code 254, 1290, 1455). ---

TEXT_END = re.compile(r"[.;:»“”!?)]\s*$")
# (the space after the dot can be missing: "3.ოჯახის წევრი", "3.(ამოღებულია …)", Criminal Procedure 3 and 53)
PART_NUM = re.compile(r"^\s*(\d+)([¹²³⁴⁵⁶⁷⁸⁹⁰]*)\.(?:\s|(?=[ა-ჰ(]))")
PART_RANGE = re.compile(r"^\s*(\d+)\s*[–-]\s*(\d+)\.")
REMOVED_NO_DOT = re.compile(r"^\s*(\d+)()\s*\((?:ამოღებულია|ძალადაკარგულია)")  # "7 (ამოღებულია …)": Criminal Code 72


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.split("\n") if line.strip()]


def _part_numbers(lines: list[str]) -> set[int]:
    """Base part numbers at the start of lines ("3." and ranges like "2–4."; "3¹." is an inserted part)."""
    out: set[int] = set()
    for line in lines:
        if m := PART_RANGE.match(line):
            out |= set(range(int(m.group(1)), int(m.group(2)) + 1))
        elif (m := PART_NUM.match(line) or REMOVED_NO_DOT.match(line)) and not m.group(2):
            out.add(int(m.group(1)))
    return out


def empty_in_force(articles: list[dict]) -> list[str]:
    """In force but no text: the text was filed somewhere else (failure; check 5)."""
    return [f"Art. {a['number_display']}: in force but has no text" for a in articles
            if a["status"] == "in_force" and not a["text"].strip()]


def headings_in_text(articles: list[dict]) -> list[str]:
    """A chapter/part heading inside the article text: glued on from the structure (failure; check 6)."""
    out = []
    for a in articles:
        own = set(a["hierarchy"])
        out += [f"Art. {a['number_display']}: heading left in text: {line[:90]}"
                for line in _lines(a["text"]) if HIERARCHY_HEAD.match(line) or line in own]
    return out


def text_flags(articles: list[dict]) -> list[tuple[str, str]]:
    """Shapes that are usually a mistake but can be legitimate: (article number, why) for the eye check."""
    flags = []
    for a in articles:
        if a["status"] != "in_force" or not a["text"].strip():
            continue
        lines = _lines(a["text"])
        if not TEXT_END.search(lines[-1]):
            flags.append((a["number_display"], "the text ends without punctuation: check the last sentence is "
                                               "complete and nothing (a note, a heading) is glued on"))
        body = [line for line in lines if " | " not in line]  # table rows have their own numbering
        seq = [int(m.group(1)) for line in body if (m := PART_NUM.match(line)) and not m.group(2)]
        if seq:
            explained = _part_numbers(a["removed_parts"]) | _part_numbers(
                [t for p in a["pending"] for t in p["text"].split("\n")])
            missing = sorted(set(range(1, max(seq) + 1)) - set(seq) - explained)
            has_note = any(line.startswith("შენიშვ") for line in lines)  # notes number their own items
            if missing or (len(seq) != len(set(seq)) and not has_note):
                flags.append((a["number_display"], "numbered parts look off (" + (f"missing {missing}" if missing
                              else "a number repeats") + "): compare the parts with matsne"))
    return flags


def status_markers(doc: ParsedDoc, articles: list[dict] | None = None) -> Check:
    arts = doc.articles
    pend = [(a, p) for a in arts for p in a.pending]
    problems = []
    for where, line in doc.yellow_outside_pending:
        problems.append(f"highlighted (yellow) line outside a bracketed pending block in Art. {where}: {line[:120]}")
    for a, p in pend:
        if p.effective_from is None:
            problems.append(f"Art. {article_display(a.key)}: pending text without a readable date")
    for a in arts:  # a repealed article has only its heading; any text means something was misfiled
        if a.status == "repealed" and a.paragraphs:
            problems.append(f"Art. {article_display(a.key)}: repealed but has text: {a.paragraphs[0][:90]}")
    problems += empty_in_force(articles or [])
    counts = Counter(a.status for a in arts)
    details = [f"repealed: {', '.join(article_display(a.key) for a in arts if a.status == 'repealed')}"]
    details += [f"pending: Art. {article_display(a.key)} from {p.effective_from}" for a, p in pend]
    return Check(5, "Status markers", not problems,
                 f"{counts['in_force']} in force, {counts['repealed']} repealed, {counts['pending']} not yet in force; "
                 f"{sum(len(a.removed_parts) for a in arts)} removed parts; {len(pend)} pending blocks",
                 problems + details)


def footnotes_separated(doc: ParsedDoc, articles: list[dict] | None = None) -> Check:
    # Footnote-like lines anywhere but the footnote list: text, future text, removed parts, headings.
    left = []
    for a in doc.articles:
        places = [("text", p) for p in a.paragraphs] + [("future text", t) for x in a.pending for t in x.text] \
            + [("removed part", r) for r in a.removed_parts] + [("heading", h) for h in a.hierarchy]
        left += [f"Art. {article_display(a.key)}: footnote left in {where}: {s[:90]}"
                 for where, s in places if FOOTNOTE_LIKE.search(s)]
    left += [f"Art. {article_display(a.key)}: removed item left in text: {p[:90]}"
             for a in doc.articles for p in a.paragraphs if REMOVED_LIKE.match(p)]
    # The Court's wording ("… ძალადაკარგულად იქნა ცნობილი") belongs to a court note, never to the law text
    # (Criminal Procedure 159, 191, 313 slipped through before 2026-12-04)
    left += [f"Art. {article_display(a.key)}: Constitutional Court note left in text: {p[:90]}"
             for a in doc.articles for p in a.paragraphs if COURT_WORDS.search(p)]
    left += headings_in_text(articles or [])
    return Check(6, "Footnotes and removed items separated", not left,
                 f"{sum(len(a.amendment_refs) for a in doc.articles)} footnotes and "
                 f"{sum(len(a.removed_parts) for a in doc.articles)} removed items moved out of the article text; "
                 f"{sum(len(a.court_notes) for a in doc.articles)} Constitutional Court notes kept apart", left)


def clean_characters(doc: ParsedDoc, known_typos: list[dict] | None = None) -> Check:
    """`known_typos`: mistakes in matsne's own text, kept as published (see quality/source-typos.json)."""
    problems, accepted = [], []
    for a in doc.articles:
        pending = [line for x in a.pending for line in x.text]
        for p in [a.title] + a.paragraphs + pending + list(a.removed_parts):
            # Georgian has no space before closing or after opening punctuation; such a space comes from
            # how the HTML was read (e.g. styled pieces joined with spaces), not from the law.
            shown = display_text(p)
            for m in re.finditer(r"\S +[.,;:)\]“]|[(„] ", shown):
                typo = next((t for t in known_typos or [] if t["article"] == article_display(a.key)
                             and t["text"] in shown and m.group(0).strip() in t["text"]), None)
                if typo:
                    accepted.append(f"Art. {article_display(a.key)}: known source spacing kept as published: «{typo['text']}»")
                else:
                    problems.append(f"Art. {article_display(a.key)}: space next to punctuation «{m.group(0)}»: {p[:80]}")
            if unicodedata.normalize("NFC", p) != p:
                problems.append(f"Art. {article_display(a.key)}: not NFC")
            if re.search(r"[\u0000-\u0008\u000b-\u001f\u007f​-‍﻿]", p):
                problems.append(f"Art. {article_display(a.key)}: control or zero-width character")
            # (a law number is Latin Roman numerals + a Georgian suffix: "№76-Iს", Criminal Procedure 332¹)
            if re.search(r"[ა-ჰ][A-Za-z]|[A-Za-z][ა-ჰ]", re.sub(r"№\s*\d+\s*[-–]\s*[IVXLC]+[ა-ჰ]+", "", p)):
                typo = next((t for t in known_typos or [] if t["article"] == article_display(a.key) and t["text"] in p), None)
                if typo:
                    accepted.append(f"Art. {article_display(a.key)}: known source typo kept as published: "
                                    f"«{typo['text']}» ({typo['reason']})")
                else:
                    problems.append(f"Art. {article_display(a.key)}: Latin letter inside a Georgian word: {p[:80]}")
            # check the text as stored (^n markers become real superscripts there)
            odd = sorted({c for c in display_text(p) if not (c.isalnum() or c.isspace() or c in ALLOWED_PUNCT)})
            if odd:
                problems.append(f"Art. {article_display(a.key)}: unexpected characters {odd}: {p[:80]}")
            if p not in pending and ("[" in p or "]" in p):
                problems.append(f"Art. {article_display(a.key)}: bracket left in text (unparsed pending block?): {p[:80]}")
    for h in sorted({h for a in doc.articles for h in a.hierarchy}):  # chapter/part headings too
        # ("[" and "]" are allowed here: matsne brackets headings of future text, e.g. "[თავი მეთერთმეტე")
        odd = sorted({c for c in display_text(h) if not (c.isalnum() or c.isspace() or c in ALLOWED_PUNCT or c in "[]")})
        if odd:
            problems.append(f"heading: unexpected characters {odd}: {h[:80]}")
    return Check(7, "Clean characters", not problems, "NFC, no control/zero-width characters, no mixed-script words, "
                 f"no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, "
                 f"pending text, removed parts); {len(accepted)} known source typos",
                 problems + accepted)


def chunk_limits(articles_out: list[dict], chunks, max_tokens: int) -> Check:
    problems = []
    over = [c for c in chunks if c.token_count > max_tokens]
    problems += [f"{c.chunk_id}: {c.token_count} tokens" for c in over]
    by_article: dict[str, list] = {}
    for c in chunks:
        by_article.setdefault(c.article_id, []).append(c)
    for a in articles_out:
        if a["status"] == "in_force" and a["text"]:
            cs = [c for c in by_article.get(a["article_id"], []) if c.status == "in_force"]
            if not cs:
                problems.append(f"{a['article_id']}: no chunk")
            elif letters_digits(" ".join(c.text for c in cs)) != letters_digits(a["text"]):
                problems.append(f"{a['article_id']}: chunks don't add up to the article text")
    sizes = sorted(c.token_count for c in chunks)
    split = sum(1 for v in by_article.values() if len(v) > 1)
    return Check(8, "Chunks fit the search model", not problems,
                 f"{len(chunks)} chunks; tokens median {sizes[len(sizes) // 2] if sizes else 0}, max {sizes[-1] if sizes else 0} "
                 f"(limit {max_tokens}); {split} articles split into several chunks", problems)


def version_changes(previous: list[dict] | None, current: list[dict]) -> Check:
    if previous is None:
        return Check(9, "Changes since the previous version explained", True, "first version: nothing to compare")
    prev = {a["article_id"]: a for a in previous}
    cur = {a["article_id"]: a for a in current}
    added, removed = sorted(set(cur) - set(prev)), sorted(set(prev) - set(cur))
    changed = sorted(k for k in set(cur) & set(prev) if cur[k]["text_sha256"] != prev[k]["text_sha256"])
    problems = [f"article disappeared: {k}" for k in removed]  # repealed articles stay as headings on matsne
    return Check(9, "Changes since the previous version explained", not problems,
                 f"{len(added)} added, {len(changed)} changed, {len(removed)} removed",
                 problems + [f"added: {added}", f"changed: {changed}"])


def eye_check(path: str, n: int, done: bool | None) -> Check:
    return Check(10, "Checked by eye (manual)", done,
                 f"{n} sample articles listed in {path}; " + ("done" if done else "waiting for a person to check"))
