"""Read a matsne PDF into article spans, independently of the HTML reader.

This is the second copy for the cross-check: it shares only the text rules in textnorm.py with the
HTML reader, never its output. Superscripts are rebuilt from the font size and position of each word
(e.g. "3" 12pt followed by a raised "1" 9.8pt -> "3^1").
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import pdfplumber

from .textnorm import ARTICLE_HEAD, article_key, clean, letters_digits

PAGE_FOOTER = re.compile(r"^https?://www\.matsne\.gov\.ge\s+\d+$")


@dataclass
class PdfDoc:
    lines: list[str]
    spans: dict[tuple[int, int], list[str]]  # article key -> lines from its heading to the next heading
    order: list[tuple[int, int]]
    preamble: list[str]
    duplicates: list[tuple[int, int]]
    pages: int
    dropped_page_break_repeats: int


def _page_lines(page) -> list[tuple[str, float]]:
    """Lines of one page with the top position of each line."""
    words = page.extract_words(extra_attrs=["size"], keep_blank_chars=False, use_text_flow=False)
    # matsne's annotation links are printed as standalone "#" marks; they are not law text
    words = [w for w in words if w["text"].strip("#")]
    for w in words:
        if w["text"].endswith("#"):  # "#" glued to the end of a word, e.g. "საშუალება.#"
            w["text"] = w["text"].rstrip("#")
    rows: list[list[dict]] = []
    extents: list[list[float]] = []  # [top, bottom] of each row
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        # Same line if the word overlaps the row vertically by more than half its height. A fixed
        # distance fails: a superscript sits 4.5 pt above its line's baseline.
        if rows:
            top, bottom = extents[-1]
            overlap = min(bottom, w["bottom"]) - max(top, w["top"])
            if overlap > 0.5 * min(bottom - top, w["bottom"] - w["top"]):
                rows[-1].append(w)
                extents[-1] = [min(top, w["top"]), max(bottom, w["bottom"])]
                continue
        rows.append([w])
        extents.append([w["top"], w["bottom"]])
    lines = []
    for row, (row_top, _) in zip(rows, extents):
        row.sort(key=lambda w: w["x0"])
        body = max(w["size"] for w in row)
        out = ""
        prev = None
        for w in row:
            is_sup = w["text"].isdigit() and w["size"] < 0.88 * body and prev is not None and w["bottom"] < prev["bottom"] - 0.5
            gap = (w["x0"] - prev["x1"]) if prev else 0
            if is_sup:
                out += f"^{w['text']}"
            elif prev is None:
                out = w["text"]
            else:
                out += (" " if gap > 0.8 else "") + w["text"]
            prev = w
        lines.append((clean(out), row_top))
    return [(ln, top) for ln, top in lines if ln and not PAGE_FOOTER.match(ln)]


def parse_pdf(path) -> PdfDoc:
    lines: list[str] = []
    dropped_repeats = 0
    with pdfplumber.open(path) as pdf:
        pages = len(pdf.pages)
        for page in pdf.pages:
            page_lines = _page_lines(page)
            # A line on a page break is drawn twice: at the bottom of one page and again, clipped, at
            # the very top of the next (its superscripts cut off). Drop that repeat.
            if (page_lines and lines and page_lines[0][1] < 6
                    and _no_sup(page_lines[0][0]) == _no_sup(lines[-1])):
                page_lines = page_lines[1:]
                dropped_repeats += 1
            lines.extend(ln for ln, _ in page_lines)

    spans: dict[tuple[int, int], list[str]] = {}
    order: list[tuple[int, int]] = []
    duplicates: list[tuple[int, int]] = []
    preamble: list[str] = []
    current: tuple[int, int] | None = None
    for line in lines:
        m = ARTICLE_HEAD.match(line)
        # an article heading starts a line and is not bracketed pending text
        if m and not line.startswith("["):
            key = article_key(m.group(1), m.group(2))
            if key in spans:
                duplicates.append(key)
            else:
                spans[key] = []
                order.append(key)
            current = key
        (spans[current] if current else preamble).append(line)
    return PdfDoc(lines, spans, order, preamble, duplicates, pages, dropped_repeats)


def _no_sup(line: str) -> str:
    return letters_digits(re.sub(r"\^\d+", "", line))
