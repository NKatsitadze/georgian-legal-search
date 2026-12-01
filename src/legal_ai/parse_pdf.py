"""Read a matsne PDF into article spans, independently of the HTML reader.

This is the second copy for the cross-check: it shares only the text rules in textnorm.py with the
HTML reader, never its output. Superscripts are rebuilt from the font size and position of each word
(e.g. "3" 12pt followed by a raised "1" 9.8pt -> "3^1").
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

import pdfplumber

from .textnorm import ARTICLE_HEAD, article_key, clean, letters_digits

PAGE_FOOTER = re.compile(r"^https?://www\.matsne\.gov\.ge\s+[\d.]+$")  # URL + registration code (may have dots)


@dataclass
class PdfDoc:
    lines: list[str]
    spans: dict[tuple[int, int], list[str]]  # article key -> lines from its heading to the next heading
    order: list[tuple[int, int]]
    preamble: list[str]
    duplicates: list[tuple[int, int]]
    pages: int
    dropped_page_break_repeats: int


def _page_lines(page) -> tuple[list[tuple[str, float]], list[str]]:
    """Lines of one page with the top position of each line, plus orphan superscript digits."""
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
    # A row made only of small digits is a superscript that didn't overlap its line enough (e.g. Tax Code
    # Art. 95³: exactly half its height). Move it into the row whose vertical range holds its bottom edge.
    sizes = sorted(w["size"] for w in words) or [0]
    body_size = sizes[len(sizes) // 2]
    i = 0
    while i < len(rows):
        row = rows[i]
        if all(w["text"].isdigit() and w["size"] < 0.88 * body_size for w in row):
            homes = [j for j in (i - 1, i + 1) if 0 <= j < len(rows)
                     and extents[j][0] < row[0]["bottom"] <= extents[j][1] + 0.5]
            # prefer the line where the digit sits right after a word ("92" then raised "1")
            adjacent = [j for j in homes if any(0 <= row[0]["x0"] - w["x1"] < 3 for w in rows[j])]
            if adjacent or homes:
                j = (adjacent or homes)[0]
                rows[j].extend(row)
                extents[j] = [min(extents[j][0], extents[i][0]), max(extents[j][1], extents[i][1])]
                del rows[i], extents[i]
                continue
        i += 1

    # A small digit (raised = superscript "92¹", lowered = subscript "M₁") belongs to the line of the word
    # it sits right after. It can land on a neighboring line, so check the lines around it for a word
    # right before it whose height contains the digit's bottom edge (raised) or top edge (lowered).
    # (Closeness of centers is the wrong test: a raised digit sits close to the line above.)
    def holds(u, w):
        raised = w["top"] < u["top"] and u["top"] - 0.5 <= w["bottom"] <= u["bottom"] + 0.5
        lowered = w["bottom"] > u["bottom"] and u["top"] - 0.5 <= w["top"] <= u["bottom"] + 0.5
        return raised or lowered

    moves = []
    for i, row in enumerate(rows):
        # (judged against the word it follows, not the page: on footnote-heavy pages the typical size is
        # close to a superscript's)
        for w in [w for w in row if w["text"].isdigit()]:
            best = None
            for j in (i, i - 1, i + 1):  # own line first
                if not 0 <= j < len(rows):
                    continue
                for u in rows[j]:
                    gap = w["x0"] - u["x1"]
                    if u is not w and -1 <= gap < 3 and w["size"] < 0.88 * u["size"] and holds(u, w):  # M₂ overlaps M by 0.2
                        if best is None or gap < best[0]:
                            best = (gap, j)
            if best and best[1] != i:
                moves.append((w, i, best[1]))
    for w, i, j in moves:
        rows[i].remove(w)
        rows[j].append(w)
    # Orphans: small digits on the last line of the page with no word they can belong to. They are the
    # superscript of a line that continues on the next page ("153¹": "1" here, "მუხლი 153." there).
    orphans: list[str] = []
    content = [r for r in rows if not PAGE_FOOTER.match(" ".join(w["text"] for w in sorted(r, key=lambda w: w["x0"])))]
    if content:
        last = content[-1]
        for w in sorted([w for w in last if w["text"].isdigit()], key=lambda w: w["x0"]):
            owners = [u for u in last if u is not w and -1 <= w["x0"] - u["x1"] < 3
                      and w["size"] < 0.88 * u["size"] and holds(u, w)]
            bigger = [u for u in last if w["size"] < 0.88 * u["size"]]
            if not owners and bigger:
                last.remove(w)
                orphans.append(w["text"])
    keep = [k for k, r in enumerate(rows) if r]
    rows, extents = [rows[k] for k in keep], [extents[k] for k in keep]

    lines = []
    for row, (row_top, _) in zip(rows, extents):
        row.sort(key=lambda w: w["x0"])
        body = max(w["size"] for w in row)
        out = ""
        prev = None
        for w in row:
            # (or a full-size digit raised well above the number it follows: Criminal Code "377" + raised "1")
            is_sup = (w["text"].isdigit() and prev is not None and w["bottom"] < prev["bottom"] - 0.5
                      and (w["size"] < 0.88 * body or (w["bottom"] < prev["bottom"] - 3
                                                       and 0 <= w["x0"] - prev["x1"] < 1 and prev["text"][-1:].isdigit())))
            gap = (w["x0"] - prev["x1"]) if prev else 0
            if is_sup:
                out += f"^{w['text']}"
            elif prev is None:
                out = w["text"]
            else:
                out += (" " if gap > 0.8 else "") + w["text"]
            prev = w
        lines.append((clean(out), row_top))
    return [(ln, top) for ln, top in lines if ln and not PAGE_FOOTER.match(ln)], orphans


def parse_pdf(path) -> PdfDoc:
    lines: list[str] = []
    dropped_repeats = 0
    reattached = 0
    orphans_from_prev: list[str] = []
    with pdfplumber.open(path) as pdf:
        pages = len(pdf.pages)
        for page in pdf.pages:
            page_lines, page_orphans = _page_lines(page)
            # Superscript digits left at the bottom of the previous page: either orphans found next to other
            # words, or a last line made only of digits.
            carry = orphans_from_prev
            separate = False  # True: the carried numbers are separate superscripts, not one split number
            # (several numbers on that last line are separate superscripts of one line, e.g. "13 13")
            if not carry and lines and re.fullmatch(r"\d{1,2}(?: \d{1,2})*", lines[-1]):
                carry = lines.pop().split()
                separate = len(carry) > 1
            orphans_from_prev = page_orphans
            if carry and page_lines and page_lines[0][1] < 6:
                # A line straddling the page break: its raised digit stays on the previous page while the
                # rest starts this page ("მუხლი 153¹" -> "1" | "მუხლი 153. …"). If this page's line already
                # has that superscript, the digit was drawn on both pages: drop the copy; otherwise reattach.
                first = page_lines[0][0]
                base = re.match(r"^(\[?\s*მუხლი\s*\d+|\d+|[ა-ჰ])", first)
                # (several digits are a copy too when each is a superscript of that line: "13 13" at the foot
                # of a page, then "მუხლი 90¹³. … VII¹³ თავით …" at the top of the next, Enforcement 90¹³)
                if base and (first[base.end():].startswith(f"^{''.join(carry)}")
                             or (separate and not Counter(carry) - Counter(re.findall(r"\^(\d+)", first)))):
                    dropped_repeats += 1
                    carry = []
                elif base and not separate and re.match(r"\s?[.)(]", first[base.end():]):
                    page_lines[0] = (f"{base.group(1)}^{''.join(carry)}{first[base.end():]}", page_lines[0][1])
                    reattached += 1
                    carry = []
            if carry:  # couldn't place them: keep them as text, so the cross-check shows it
                lines.append(" ".join(carry))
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
