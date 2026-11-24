"""Text rules shared by the HTML and PDF readers: cleaning, article headings, footnotes, dates.

Superscripts are written as "^n" in extracted text (Art. 3¹ -> "3^1"), so they can't be confused with
ordinary digits ("31").
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date

ZERO_WIDTH = dict.fromkeys([0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0x00AD], None)  # zero-width chars + soft hyphen
SUPERSCRIPT_DIGITS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def clean(s: str) -> str:
    """NFC, no zero-width characters, no non-breaking spaces, single spaces."""
    s = unicodedata.normalize("NFC", s).translate(ZERO_WIDTH).replace("\xa0", " ")
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r"\^(?:\s*\^)+", "^", s)  # nested/empty <sup> tags: "2^^1" -> "2^1"
    s = re.sub(r" *\^ *(\d+)", r"^\1", s)  # "3 ^1" / "3^ 1" -> "3^1"
    s = re.sub(r"\^(\d+)\^(\d+)", r"^\1\2", s)  # one superscript split over two <sup> tags: "165^1^2" -> "165^12"
    s = re.sub(r"\^(?!\d)", "", s)  # a marker with no digit after it ("208^2^") is noise
    return s.strip()


def letters_digits(s: str) -> str:
    """Comparison key: only Georgian/Latin letters, digits and superscript markers.

    Used to compare the HTML and PDF copies; it ignores spacing, line breaks and punctuation, which
    differ between the two formats without changing the law's words or numbers.
    """
    return "".join(c for c in clean(s) if c.isalnum() or c == "^")


# --- article numbers -------------------------------------------------------------------------

# (the period after the number is optional: Admin Offences Art. 208¹'s heading is just "მუხლი 208¹")
# (or a "(" right after the number: "[მუხლი 159^9 (ამოღებულია) (ამოქმედდეს 2030 …)]")
ARTICLE_HEAD = re.compile(r"^\[?\s*მუხლი\s*(\d+)(?:\s*\^\s*(\d+))?\s*(?:\.\s*|(?=\()|$)(.*)$", re.S)
REPEALED_WORDS = re.compile(r"ამოღებულია|ძალადაკარგულია|ძალადაკარგულად")


def article_key(base: str | int, sup: str | int | None) -> tuple[int, int]:
    return int(base), int(sup or 0)


def article_slug(key: tuple[int, int]) -> str:
    """(3, 1) -> "3.1"; (3, 0) -> "3"."""
    return f"{key[0]}.{key[1]}" if key[1] else str(key[0])


def article_display(key: tuple[int, int]) -> str:
    """(3, 1) -> "3¹"."""
    return f"{key[0]}{str(key[1]).translate(SUPERSCRIPT_DIGITS)}" if key[1] else str(key[0])


def display_text(s: str) -> str:
    """Turn "^n" markers into real superscript digits, for text shown to people or embedded."""
    return re.sub(r"\^(\d+)", lambda m: m.group(1).translate(SUPERSCRIPT_DIGITS), s)


# --- structure ---------------------------------------------------------------------------------

HIERARCHY_LEVELS = {"წიგნი": 0, "ნაწილი": 1, "კარი": 2, "თავი": 3, "ქვეთავი": 4, "განყოფილება": 4}
HIERARCHY_HEAD = re.compile(r"^\[?\s*(" + "|".join(HIERARCHY_LEVELS) + r")\s+\S+")

# Signature block at the end of a law ("საქართველოს პრეზიდენტი მ. სააკაშვილი", "თბილისი, …").
CLOSING_START = re.compile(r"^(საქართველოს\s+პრეზიდენტი|საქართველოს\s+პარლამენტის\s+თავმჯდომარე)\b")

# Amendment footnote, e.g.
#   საქართველოს 2013 წლის 12 ივნისის ორგანული კანონი №729 – ვებგვერდი, 04.07.2013წ.
#   საქართველოს 2000 წლის 14 ივნისის კანონი №380 – სსმ I, №24, 30.06.2000წ., მუხ.65
FOOTNOTE = re.compile(
    r"^საქართველოს\s*(?:საკონსტიტუციო\s*სასამართლოს\s*)?\d{4}\s*წლის\s*\d{1,2}\s*\S+?\s*.{0,80}?№"
    r".{0,160}?\d{1,2}\s*\.\s*\d{1,2}\s*\.?\s*\d{4}\s*(?:წ\s*\.?)?"  # ("30.052006წ." lacks a dot)
    # optional trailing reference: ", მუხ.65", ", გვ.83", ", მუხ.398-399"
    r"(?:\s*,?\s*(?:მუხ|გვ)\s*\.?\s*[\d\-–]+)*\s*[.;]?$"
)
def compact_numbers(s: str) -> str:
    """Remove spaces inside numbers and dates: matsne's HTML sometimes splits "№1588" into "№1 58 8"
    and "03.12.2013" into "03 .1 2 .2013" (separately styled pieces). Used for footnotes only: in law
    text a space between digits can be real ("10 000")."""
    return re.sub(r"(?<=[\d.№])\s+(?=[\d.])", "", s)


# 1991 laws cite the Supreme Council's gazette with no number and a month name:
#   საქართველოს 1991 წლის 30 იანვრის კანონი – საქართველოს რესპუბლიკის უზენაესი საბჭოს უწყებები, №1, იანვარი, 1991 წ., მუხ.38
FOOTNOTE_1991 = re.compile(
    r"^საქართველოს\s*\d{4}\s*წლის\s*\d{1,2}\s*\S+\s*(?:ორგანული\s*)?კანონი\s*[–-]\s*საქართველოს\s*რესპუბლიკის"
    r"\s*უზენაესი\s*საბჭოს\s*უწყებები\s*,.{0,60}?\d{4}\s*წ\s*\.?(?:\s*,?\s*მუხ\s*\.?\s*[\d\-–]+)?\s*\.?$"
)


def is_footnote(line: str) -> bool:
    line = compact_numbers(line)
    return bool(FOOTNOTE.match(line) or FOOTNOTE_1991.match(line))


# Anything that *starts* like a footnote; used by the check that no footnote is left unrecognized.
FOOTNOTE_LIKE = re.compile(r"^საქართველოს\s+(?:საკონსტიტუციო\s+სასამართლოს\s+)?\d{4}\s*წლის\s")

# A removed part or item, e.g.
#   "4. (ამოღებულია - 29.09.2020, №7177) ."   "4^1. (ამოღებულია)"   "ბ) (ამოღებულია - 06.03.2024, №4056);"
#   "ბ.ა) (ამოღებულია …);"   "7^1 . (ამოღებულია …)."   "5.^1 (ამოღებულია …)."   "ა^1 ) (ამოღებულია …);"
_SUP = r"(?:\s*\^\d+)?"
# (the last form, a letter label without ")", is a typo in the Tax Code: "დ^1 (ამოღებულია …)")
_LABEL = rf"(?:\d+{_SUP}\s*\.{_SUP}|[ა-ჰ]+{_SUP}(?:\.[ა-ჰ]+{_SUP})*\s*\)|[ა-ჰ]{_SUP})"
REMOVED_PART = re.compile(rf"^({_LABEL})\s*\(\s*(?:ამოღებულია|ძალადაკარგულია)[^)]*\)\s*[.;,]?\s*$")
# Looser: any short label followed by a removal note. Used by the check that nothing removal-like is
# left in the article text.
REMOVED_LIKE = re.compile(r"^\S{1,14}\s*\(\s*(?:ამოღებულია|ძალადაკარგულია)")

# --- pending (not yet in force) text -----------------------------------------------------------

MONTHS = {
    "იანვ": 1, "თებ": 2, "მარტ": 3, "აპრ": 4, "მაის": 5, "ივნ": 6,
    "ივლ": 7, "აგვ": 8, "სექტ": 9, "ოქტ": 10, "ნოემ": 11, "დეკ": 12,
}
PENDING_END = re.compile(r"\(\s*ამოქმედდეს\s+(\d{4})\s*წლის\s+(\d{1,2})\s+([ა-ჰ]+?)(?:იდან|დან)\s*\)\s*\]")


def parse_georgian_date(year: str, day: str, month_word: str) -> date | None:
    for prefix, month in MONTHS.items():
        if month_word.startswith(prefix):
            return date(int(year), month, int(day))
    return None
