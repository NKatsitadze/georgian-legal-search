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
    """NFC, no zero-width characters, no non-breaking spaces or hyphens, single spaces."""
    # (U+2011, the non-breaking hyphen: Criminal Code 59 "მე‑3")
    s = unicodedata.normalize("NFC", s).translate(ZERO_WIDTH).replace("\xa0", " ").replace("\u2011", "-")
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
# A repealed article's title IS the marker: "(ამოღებულია)", "( ამოღებულია )", "(ძალადაკარგულია - …)". A real title
# can contain the word: "ანდერძის ძალადაკარგულად გამოცხადების საფუძვლები" (Civil Code 1402, in force).
# matsne also misspells the marker once as "(ამოღებული" (Enforcement 95, HTML and PDF): accepted only as the
# whole title in brackets, since "ამოღებული …" ("seized …") can start a real title.
REPEALED_TITLE = re.compile(r"^\(?\s*(?:ამოღებულია|ძალადაკარგულია)\b|^\(\s*ამოღებული\s*\)?\s*$")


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

# Signature block at the end of a law ("საქართველოს პრეზიდენტი მ. სააკაშვილი", "თბილისი, …"). Soviet-era laws
# are signed by the Presidium of the Supreme Soviet (Admin Offences Code, 1984: "საქართველოს სსრ უმაღლესი საბჭოს
# პრეზიდიუმის თავმჯდომარე პ. გილაშვილი"; found 2026-12-01 by the "ends without punctuation" flag).
CLOSING_START = re.compile(r"^(საქართველოს\s+პრეზიდენტი|საქართველოს\s+პარლამენტის\s+თავმჯდომარე"
                           r"|საქართველოს\s+სსრ\s+უმაღლესი\s+საბჭოს\s+პრეზიდიუმის\s+თავმჯდომარე)\b"
                           # only a name may follow: "საქართველოს პრეზიდენტი და საქართველოს პრემიერ-მინისტრი
                           # უფლებამოსილი არიან …" is law text (General Administrative Code Art. 160)
                           r"(?=.{0,50}$)")

# Amendment footnote, e.g.
#   საქართველოს 2013 წლის 12 ივნისის ორგანული კანონი №729 – ვებგვერდი, 04.07.2013წ.
#   საქართველოს 2000 წლის 14 ივნისის კანონი №380 – სსმ I, №24, 30.06.2000წ., მუხ.65
FOOTNOTE = re.compile(
    # (matsne's own misspellings "საქართველს" and "საამართლოს" are accepted: Criminal Code 43, 171, 381)
    r"^საქართველო?ს\s*(?:საკონსტიტუციო\s*სას?ამართლოს\s*)?\d{4}\s*წლის\s*\d{1,2}\s*\S+?\s*.{0,80}?№"
    r".{0,160}?\d{1,2}\s*\.\s*\d{1,2}\s*\.?\s*\d{4}\s*(?:წ\s*\.?)?"  # ("30.052006წ." lacks a dot)
    # optional trailing reference: ", მუხ.65", ", გვ.83", ", მუხ.398-399"
    r"(?:\s*,?\s*(?:მუხ|გვ)\s*\.?\s*[\d\-–]+)*\s*[.;,]?$"  # ("29.06.2018წ," ends in a comma: Road Traffic 62)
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


# Older footnotes (Admin Offences Code): the issuer is a Soviet-era or early-1990s body and the source is a
# printed gazette, e.g.
#   "საქართველოს სსრ უმაღლესი საბჭოს პრეზიდიუმის 1985 წლის 16 ოქტომბრის ბრძანებულება №408 – საქართველოს სსრ
#    უმაღლესი საბჭოს უწყებები, №10-ის დანართი, ოქტომბერი, 1985 წ., მუხ.370"
#   "საქართველოს რესპუბლიკის სახელმწიფო საბჭოს 1992 წლის 3 აგვისტოს დეკრეტი – … კრებული, ტ.I, 1992 წ., მუხ.128"
#   "საქართველოს რესპუბლიკის 1994 წლის 17 მარტის კანონი №436 – საქართველოს პარლამენტის უწყებები, №16, …"
#   "საქართველოს საკონსტიტუციო სასამართლოს პლენუმის 2016 წლის 22 დეკემბრის განჩინება №1/16/770 – ვებგვერდი, …"
_ISSUER = (r"საქართველო?ს\s*(?:სსრ\s*|რესპუბლიკის\s*)?"
           r"(?:(?:უმაღლესი|უზენაესი)\s*საბჭოს\s*(?:პრეზიდიუმის\s*)?|სახელმწიფო\s*საბჭოს\s*|"
           r"საკონსტიტუციოს?\s*სას?ამართლოს\s*(?:პლენუმის\s*|(?:პირველი|მეორე)\s*კოლეგიის\s*|"
           r"განმწესრიგებელი\s*სხდომის\s*)?)?")
# (Civil Procedure: "… პირველი კოლეგიის 2004 წლის …" (97), "… განმწესრიგებელი სხდომის … საოქმო ჩანაწერი №1/7/681" (198),
# matsne's misspelling "საკონსტიტუციოს სასამართლოს" (212))
_ACT = r"(?:ორგანული\s*)?(?:კანონი|ბრძანებულება|დეკრეტი|დადგენილება|გადაწყვეტილება|განჩინება|საოქმო\s*ჩანაწერი)"
_SOURCE = r"(?:უწყებ|კრებულ|ვებგვერდი|სსმ|მაცნე|გაზეთ|ბიულეტენ)"
# (it must end the way citations end, with a year, a date or an article/page number, so a removed part that
# quotes a decision inside brackets, "4. (ძალადაკარგულია - … ვებგვერდი, 09.01.2018წ.)", is not taken for one)
FOOTNOTE_OLD = re.compile(rf"^{_ISSUER}\d{{4}}\s*წლის\s*\d{{1,2}}\s*\S+\s*{_ACT}\s*(?:№\s*\S+(?:\s+\d\S*)*\s*)?[–-]\s*.{{0,120}}?{_SOURCE}"
                          rf".{{0,160}}?(?:\d{{4}}\s*(?:წწ?\s*\.?)?|(?:მუხ|გვ)\s*\.?\s*[\d\-–]+)\s*[.;]?$")
# The same without a source, as matsne prints it in a few places ("საქართველოს რესპუბლიკის 1994 წლის 14 ივნისის
# კანონი №519", Admin Offences 157, 209, 295): the whole line is only issuer, date, act and number.
FOOTNOTE_BARE = re.compile(rf"^{_ISSUER}\d{{4}}\s*წლის\s*\d{{1,2}}\s*\S+\s*{_ACT}\s*№\s*[\d/\-–]+\s*\.?$")
# A correction note: "შეცდომის გასწორება - სსმ I, №5, 21.03.2002 წ., გვ.11" (Civil Code 597)
ERRATUM = re.compile(rf"^შეცდომის\s+გასწორება\s*[–-]\s*.{{0,40}}{_SOURCE}.{{0,80}}$")


def is_footnote(line: str) -> bool:
    line = compact_numbers(line)
    return bool(FOOTNOTE.match(line) or FOOTNOTE_1991.match(line) or FOOTNOTE_OLD.match(line)
                or FOOTNOTE_BARE.match(line) or ERRATUM.match(line))


# Anything that *starts* like a footnote, or cites a publication with a year; used by the check that no
# footnote is left unrecognized (in the text, pending text, removed parts and headings).
FOOTNOTE_LIKE = re.compile(
    rf"^(?:{_ISSUER}\d{{4}}\s*წლის\s|შეცდომის\s+გასწორება)"
    rf"|[–-]\s*{_SOURCE}\S*\s*(?:I\s*,|,|\d).{{0,60}}(?:\d{{4}}\s*წ\s*\.?|მუხ\s*\.?\s*\d+)\s*\.?$")

# A removed part or item, e.g.
#   "4. (ამოღებულია - 29.09.2020, №7177) ."   "4^1. (ამოღებულია)"   "ბ) (ამოღებულია - 06.03.2024, №4056);"
#   "ბ.ა) (ამოღებულია …);"   "7^1 . (ამოღებულია …)."   "5.^1 (ამოღებულია …)."   "ა^1 ) (ამოღებულია …);"
_SUP = r"(?:\s*\^\d+)?"
# (the last form, a letter label without ")", is a typo in the Tax Code: "დ^1 (ამოღებულია …)"; a number without
# its dot is one in the Criminal Code: "7 (ამოღებულია - 01.06.2017, №944).", Art. 72)
_LABEL = rf"(?:\d+{_SUP}\s*\.?{_SUP}|[ა-ჰ]+{_SUP}(?:\.[ა-ჰ]+{_SUP})*\s*\)|[ა-ჰ]{_SUP})"
# (it can end in a doubled dot: "10. (ამოღებულია - 20.03.2020, №5862)..", Criminal Procedure 114)
REMOVED_PART = re.compile(rf"^({_LABEL})\s*\(\s*(?:ამოღებულია|ძალადაკარგულია)[^)]*\)\s*(?:\.\.|[.;,])?\s*$")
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


# A Constitutional Court note matsne appends in brackets to the article text (shown in purple on the site),
# e.g. Civil Code 185: "… (არაკონსტიტუციურად იქნა ცნობილი 185-ე მუხლის ის ნორმატიული შინაარსი, … ) -".
# It is not law text: it is kept in `court_notes`.
COURT_NOTE = re.compile(r"\s*\(((?:არაკონსტიტუციურად|საკონსტიტუციო\s+სასამართლოს)[^()]*(?:\([^()]*\)[^()]*)*)\)\s*[-–]?\s*$")
# The same kind of note when the Court voided a part: Civil Code 254 "… (ძალადაკარგულად იქნა ცნობილი 254-ე
# მუხლის მე-6 ნაწილი) -", 1290 and 1455 "(ძალადაკარგულია 1290-ე მუხლის ის ნორმატიული შინაარსი, …) -"
# (found 2026-12-01 by the "ends without punctuation" flag). Words must follow directly and the line must end
# in ") -": "(ძალადაკარგულია - 15.12.2022, №2400)" style markers are something else and must not match.
COURT_NOTE_VOID = re.compile(
    r"\s*\((ძალადაკარგულ(?:ად\s+იქნა\s+ცნობილი|ია)\s+(?![-–])[^()]*(?:\([^()]*\)[^()]*)*)\)\s*[-–]\s*$")
# The Court's wording inside any bracketed note: "(191-ე მუხლის მე-3 ნაწილი ძალადაკარგულად იქნა ცნობილი) -"
# (Criminal Procedure 191), "(ძალადაკარგულად იქნა ცნობილი: ა) …" over several paragraphs (313; Civil Procedure 426).
COURT_WORDS = re.compile(r"(?:ძალადაკარგულად|არაკონსტიტუციურად)\s+იქნა\s+ცნობილი")
LIST_LABEL = re.compile(r"^[ა-ჰ](?:\.[ა-ჰ])*\)\s")  # "ა) ", "ა.ბ) ": their ")" opens nothing


def paren_balance(line: str) -> int:
    line = LIST_LABEL.sub("", line)
    return line.count("(") - line.count(")")


def trailing_court_note(line: str) -> tuple[str, str] | None:
    """(text before, note) when the line ends with a bracketed court note that opens at the line start or after a
    sentence ("… შესაბამისად. (ძალადაკარგულად იქნა ცნობილი …)", Civil Procedure 271); else None."""
    m = re.search(r"\)\s*[-–]?\s*$", line)
    if not m:
        return None
    depth = 0
    for k in range(m.start(), -1, -1):  # walk back to the "(" matching the final ")"
        depth += {")": 1, "(": -1}.get(line[k], 0)
        if depth == 0:
            before, note = line[:k].rstrip(), line[k + 1:m.start()].strip()
            if COURT_WORDS.search(note) and (not before or re.search(r"[.;:]$", before)):
                return before, note
            return None
    return None

