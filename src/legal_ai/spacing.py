"""Decide doubtful spaces in the HTML text using the PDF.

matsne's HTML (exported from Word) writes real spaces as &nbsp;, and the line breaks of its source code
between styled pieces also read as spaces, even inside a number or word ("№1 58 8", "G allus"). The HTML
reader replaces each such source-code line break with MARK. Here each MARK is looked up in the PDF by the
letters around it: if the PDF has no space at that spot, the MARK is removed; if it has a space, it
becomes a space; if the spot can't be found (e.g. inside tables, where the PDF reads cells in another
order) or falls on a PDF line break, it stays a space (what a browser shows).
"""

from __future__ import annotations

from collections import Counter

MARK = "⁣"  # INVISIBLE SEPARATOR: a doubtful space, resolved here
CONTEXT = 14  # letters on each side used to find the spot in the PDF
CLOSING = set(".,;:)]!?»”“")  # Georgian quotes open with „ and close with “
OPENING = set("([«„")


def _is_char(c: str) -> bool:
    return c.isalnum() or c == "^"


class PdfSpacing:
    def __init__(self, pdf_lines: list[str]):
        chars: list[str] = []
        gaps: list[str] = []  # gap after chars[i]: "none" | "space" | "line"
        pending = None
        for line in pdf_lines:
            if chars:
                pending = "line"
            for c in line:
                if _is_char(c):
                    if chars:
                        gaps.append(pending or "none")
                    chars.append(c)
                    pending = None
                elif c.isspace():
                    pending = pending if pending == "line" else "space"
        gaps.append("line")
        self.text = "".join(chars)
        self.gaps = gaps

    def gap_at(self, left: str, right: str) -> str | None:
        """Gap type where `left` ends and `right` begins, if every occurrence in the PDF agrees."""
        if not left or not right:
            return None
        needle, found, start = left + right, set(), 0
        while (p := self.text.find(needle, start)) != -1:
            found.add(self.gaps[p + len(left) - 1])
            start = p + 1
        return found.pop() if len(found) == 1 else None


def resolve(s: str, pdf: PdfSpacing, stats: Counter) -> str:
    if MARK not in s:
        return s
    out, i = [], 0
    for i, piece in enumerate(s.split(MARK)):
        if i == 0:
            out.append(piece)
            continue
        before = "".join(out)
        left = "".join(c for c in before if _is_char(c))[-CONTEXT:]
        right = "".join(c for c in piece if _is_char(c))[:CONTEXT]
        if not left or not right:  # at the edge of the string: nothing to separate
            stats["dropped at edge"] += 1
            out.append(piece)
            continue
        boundary_has_space = (before[-1:].isspace() or piece[:1].isspace())
        # The PDF lookup sees only letters and digits, so for "57⁴" MARK ", 63" it finds the space that
        # follows the comma. Georgian text has no space before closing or after opening punctuation.
        next_to_punct = piece[:1] in CLOSING or before[-1:] in OPENING
        gap = None if boundary_has_space or next_to_punct else pdf.gap_at(left, right)
        if next_to_punct and not boundary_has_space:
            stats["removed (next to punctuation)"] += 1
            out.append(piece)
        elif boundary_has_space:
            stats["already spaced"] += 1
            out.append(piece)
        elif gap == "none":
            stats["removed (no space in PDF)"] += 1
            out.append(piece)
        elif gap == "space":
            stats["kept (space in PDF)"] += 1
            out.append(" " + piece)
        else:
            stats["kept (PDF can't tell)"] += 1
            out.append(" " + piece)
    return "".join(out)

