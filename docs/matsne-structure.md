# How matsne.gov.ge pages are structured

Findings from Phase 1, step 3 (2026-11-24). Based on the current consolidated version of all 7 laws
(HTML) and the PDFs of the Labor Code (version 29) and Tax Code (version 248). Raw files are in
`data/raw/` (listed with SHA-256 in `data/raw/manifest.jsonl`).

## The 7 documents

| law_id | matsne ID | number | adopted | type | versions | newest version |
|---|---|---|---|---|---|---|
| labor-code | 1155567 | 4113-რს | 17/12/2010 | organic law | 30 | 16/09/2026 |
| tax-code | 1043717 | 3591 | 17/09/2010 | law | 249 | 28/10/2026 |
| civil-code | 31702 | 786 | 26/06/1997 | law | 141 | 25/06/2026 |
| admin-offences-code | 28216 | 161 | 15/12/1984 | law | 643 | 13/10/2026 |
| consumer-rights | 5420598 | 1455-VIIIმს-Xმპ | 29/03/2022 | law | 4 | 15/12/2023 |
| personal-data | 5827307 | 3144-XIმს-Xმპ | 14/06/2023 | law | 10 | 10/06/2026 |
| entrepreneurs | 5230186 | 875-Vრს-Xმპ | 02/08/2021 | law | 14 | 26/11/2025 |

All 7 pages are labeled "კონსოლიდირებული ვერსია (საბოლოო)" (final consolidated version) and have no
loss-of-force date. Repealed predecessors that must **not** be used: personal data 2011 law (1561437,
lost force 01/03/2024), entrepreneurs 1994 law (28408).

## Versions and URLs

- `/ka/document/view/<id>` shows the newest consolidated version.
- Versions are numbered from 0 (oldest) to N−1 (newest), in the order of the "კონსოლიდირებული
  პუბლიკაციები" list on the page. A specific version: `/ka/document/view/<id>/<n>` (or `?publication=<n>`).
- PDF of version n: `/ka/document/download/<id>/<n>/ge/pdf`. The page links to the PDF of the version
  it shows, so the HTML and PDF of one version can be paired exactly.
- The version list sometimes has the same date twice (several amendments consolidated on one day).
  So the **version number**, not the date, identifies a version.

## Two markup families

**A. "Old style"** (labor, tax, civil, admin offences)
- Every structural heading (book, part, chapter, article) is
  `<a class="oldStyleDocumentPart" name="part_N" uid="N">…</a>`.
- Usually inside `<p class="muxlixml">` (article), `tavixml` / `tavisataurixml` (chapter),
  `karixml` / `karisataurixml` (part), `gansakutrebulinacilixml` (special part); paragraphs are
  `<p class="abzacixml">`.
- **Not reliable:** the Labor Code has only 3 `muxlixml` and 21 `abzacixml`, but 122 heading links.
  Parse by the heading links and the "მუხლი N." text, not by the paragraph classes.

**B. "Structured"** (consumer rights, personal data, entrepreneurs)
- Each unit has an anchor `<a name='DOCUMENT:1;PART:1;CHAPTER:1;ARTICLE:1;'>` followed by tables with
  ids `…;_Title` and `…;_Content`. The anchor gives the hierarchy directly.

## Article numbers
- Inserted articles have superscripts in HTML: `მუხლი 54<sup>1</sup>`. Text extraction (HTML or PDF)
  turns this into "54 1", which looks like two numbers. Take numbers from the HTML `<sup>`, and normalize
  both sides the same way when comparing.
- Zero-width spaces (U+200B) appear inside numbers ("66 ​​​ 2"). Remove them before parsing.

## Text that is not in force yet
- The **current wording stays in place**; the future wording follows it in square brackets, ending with
  the effective date:
  `[2¹. …new text… (ამოქმედდეს 2030 წლის 1 იანვრიდან)]`
- A whole article can be replaced the same way: `[მუხლი 61¹. …full new article… (ამოქმედდეს 2027 წლის
  1 სექტემბრიდან)]`, right after the current article and its footnotes.
- A brand-new future article appears only in brackets (e.g. admin offences Art. 44², from 1 July 2027).
- The bracketed text is highlighted with `background-color:#ffff00` (sometimes `background:yellow`).
  Admin offences has ~1,300 highlighted spans, belonging to 27 bracketed blocks.
- "ამოქმედდეს" also appears in ordinary text (final provisions: "ეს კანონი ამოქმედდეს
  გამოქვეყნებისთანავე"). Only the bracketed form `(ამოქმედდეს <date>)]` marks pending text.
- **Checks for the parser:** every yellow span lies inside a bracketed block; every bracketed block has a
  date the parser can read; every bracket opens and closes.

## Amendment footnotes
- Lines like `საქართველოს 2020 წლის 29 სექტემბრის ორგანული კანონი №7177 – ვებგვერდი, 05.10.2020წ.`
  after a part or article name the amending law.
- Some codes mark them with class `MyPetit` (admin offences: 2,546; tax: 32), but the Labor Code writes
  them as plain paragraphs. **Detect them by the text pattern**, and use the class only as a cross-check.

## PDF
- Text extraction works well with both pypdf (BSD) and pdfplumber (MIT): 99% Georgian letters, no
  broken or private-use characters (Labor Code 42 pages, Tax Code 211 pages).
- The PDF contains the pending (bracketed) text too: Tax Code 4/4 date notes, Labor Code 1/1.
- pypdf prints a harmless "incorrect startxref pointer" warning on these files.
- So the HTML ↔ PDF cross-check in the plan is workable.

## Learned while parsing the Labor Code (step 4)
- **Some headings have no heading link.** Labor Code Art. 14¹, 75 and 76 are plain paragraphs. Without
  handling, 75 and 76 showed up as stray text, and 14¹ was silently merged into Art. 14 (only the PDF
  cross-check would have caught that). The parser now also accepts a short block that reads exactly like
  a heading, and the report lists every such case.
- **`<br>` inside footnotes**: one footnote can be split over several lines mid-sentence. Blocks are joined,
  then split again only where a complete footnote starts.
- **Document order ≠ numeric order**: Art. 52¹–52⁴ come after Art. 69. The numbering check tests that
  the set is complete, not the order.
- **Repealed items say "(ამოღებულია)"** in this code, not "ძალადაკარგულია". Both are treated as repealed.
- **The signature block** at the end ("საქართველოს პრეზიდენტი …", place, date, number) is stored
  separately, not as article text.
- **PDF page breaks**: a line on a page break is drawn twice, at the bottom of one page and clipped at the
  top of the next (its superscript cut off). The PDF reader drops that repeat (2 in the Labor Code's 42 pages).
- **PDF superscripts** sit ~4.5 pt above the line, so lines are grouped by vertical overlap, not by a fixed
  distance.
- **Version URLs**: `/ka/document/view/<id>?publication=<n>` opens version n (checked). Older versions are
  labeled with their validity period, e.g. "კონსოლიდირებული ვერსია (16/04/2025 - 16/09/2026)", which gives
  exact `valid_to` dates for the history.
- **Annotation links**: matsne adds small "#" links (class `urlWithAnnotation`, with a `data-annotation`
  label) pointing to related material, e.g. EU court case law on justice.gov.ge. They print as "#" in both
  HTML and PDF, so the HTML ↔ PDF check (letters and digits only) couldn't see them; 20 ended up in the
  Labor Code text. Now removed from the text, kept as `annotations` metadata, and the clean-characters
  check fails on any unexpected symbol.
- **The search model's tokenizer turns "3¹" into "31"**, so the model can't tell Art. 3¹ from Art. 31.
  Citations use our own IDs (`labor-code:3.1`), so answers aren't affected; matters only if someone
  searches by article number (Phase 3: keyword search can handle that).

## Learned from the Tax, Civil and Administrative Offences codes (step 5)
- **The document can span several sections** (Tax Code): text continues after `div.Section1` inside
  `div#maindoc`, which also holds matsne's page title (not in the PDF) and inline `<style>` blocks.
- **Loose text next to paragraphs**: a footnote's `<i>` pieces can sit directly inside a `<div>` beside
  `<p>`s. These runs are gathered into their own block, so no text is skipped.
- **Word-made HTML spacing**: real spaces are `&nbsp;`; source-code line breaks between styled pieces show as
  spaces even inside numbers and words ("№1 58 8", "G allus"). Each such spot is decided with the PDF
  (`spacing.py`): Tax Code 266 removed, 35 kept.
- **Removed items come in many shapes**: "ბ) (ამოღებულია …);", "ბ.ა)", "7¹ .", "5.¹", and a typo without ")"
  ("დ¹ (ამოღებულია …)"). A check fails if any removal-like line stays in the text.
- **Headings**: Civil Code writes "წიგნი პირველი" / "კარი პირველი" with the title as a separate heading;
  sub-sections "I. …", "II. …" have no level word. Unnamed headings end when a named heading skips a level.
  Admin Offences: "მუხლი153⁵" (no space), "მუხლი 208¹" (no period, no title), "[მუხლი 159⁹ (ამოღებულია)
  (ამოქმედდეს 2030 …)]" (an article that will be repealed in 2030).
- **Pending text variants**: one bracket can hold several new articles (103³ + 103⁴, one date); matsne can
  leave out the opening "[" of a fully highlighted new article (165²², from 2030). Highlighting is measured
  by the share of highlighted *letters* (a highlight can cover just a final ".").
- **Footnote formats**: missing spaces ("დეკემბრისკანონი"), "წ ., მუხ .399", "გვ.83", dates missing a dot
  ("30.052006წ."), and 1991 laws citing the Supreme Council gazette without a number.
- **Superscripts**: multi-digit superscripts split over two `<sup>` tags ("165¹²"); nested/empty `<sup>`.
- **PDF**: footer registration codes with dots; tables read in another order (compared by character
  counts); subscripts (M₂) overlapping their letter; raised digits split from their line at page breaks
  (sometimes drawn on both pages). A few raised digits still land wrongly on footnote-dense pages: such
  articles pass only if letters and digit counts are identical, and go into the eye-check sample.
- **A typo in the official text**: Admin Offences 51² "მოხსნa" (Latin a). Kept as published and listed in
  `quality/source-typos.json`.

## Learned from the three structured laws (step 5)
- Anchors `DOCUMENT:1;[PART:n;]CHAPTER:n;ARTICLE:n;` plus `HEADER`, `PREAMBLE`, `FOOTER` (signature) and
  `POINT` (numbered parts inside an article, no title). Each unit has a `…_Title` and/or `…_Content` table.
- The same reader handles both families: title tables are marked as headings, the FOOTER table as the
  closing block, and one-cell layout tables are read as paragraphs. Only a table's *own* rows are read (a
  nested table's rows would otherwise be read twice: the signature block appeared twice at first).
- Chapter titles: `<center><b><div>თავი III</div>title</b></center>` – the title is loose text after a
  `<div>`; synthetic blocks inherit the heading mark of the element they come from.
- No highlighted pending text and no `MyPetit` footnotes in these three (as of the versions parsed).

## Learned while writing the quality report (step 6)
- **Spacing next to punctuation**: about 800 wrong spaces ("57⁴ , 63", "ა )", "(G allus") had passed every
  check, because the HTML-vs-PDF comparison looks only at letters and digits (and at character counts
  without spaces for tables). Three causes, all fixed:
  - the PDF lookup for a doubtful space sees only letters and digits, so for "57⁴" + break + ", 63" it
    found the space *after* the comma. A break next to closing or opening punctuation is now dropped;
  - a source-code line break at the start or end of a text piece (`<span>ა</span>\n) `) was not marked as
    doubtful, only fully blank gaps were. Now it is;
  - table cells joined every styled piece with a space and kept line breaks inside a row. Now pieces are
    joined directly, with a space only between paragraphs in a cell, and each row is one line.
- Check 7 now also covers pending text and removed parts, and fails on a space before closing or after
  opening punctuation. matsne's own odd spacing (in the PDF too) is listed in `quality/source-typos.json`.

## Learned while drafting test questions (Phase 2, 2026-11-25)
The agents drafting questions read hundreds of articles closely and flagged odd lines. All were parser gaps:
- **Older footnote formats** (Admin Offences, 678 lines in 327 articles): the issuer is "საქართველოს სსრ
  უმაღლესი საბჭოს პრეზიდიუმის", "საქართველოს რესპუბლიკის სახელმწიფო საბჭოს", "საქართველოს რესპუბლიკის" (1991–95
  laws) or "საქართველოს საკონსტიტუციო სასამართლოს პლენუმის", and the source a printed gazette ("…უწყებები, №16,
  მარტი, 1994 წ., მუხ.308"). A few are cut short by matsne itself ("…1994 წლის 14 ივნისის კანონი №519", no
  source). Also an erratum note: "შეცდომის გასწორება - სსმ I, №5, 21.03.2002 წ., გვ.11" (Civil 597).
- **Footnotes inside bracketed future text** and **inside heading tables** of the structured laws (the footnote of
  a chapter title sits in the `_Title` table).
- **Constitutional Court notes** in brackets at the end of the text: "(არაკონსტიტუციურად იქნა ცნობილი … ) -"
  (Civil 185). Kept in `court_notes`.
- **Repealed titles are the marker itself** ("(ამოღებულია)", "(ძალადაკარგულია)"). A real title can contain
  "ძალადაკარგულად" ("ანდერძის ძალადაკარგულად გამოცხადების საფუძვლები", Civil 1402): matching the word anywhere
  wrongly repealed 3 Civil Code articles.

## Learned from the pattern checks (2026-12-01)
The new "ends without punctuation" flag (check 3) found two things both matsne copies share, so the
HTML-vs-PDF comparison could never see them:
- **Constitutional Court notes also start with "ძალადაკარგულ…"**, not only "არაკონსტიტუციურად"/"საკონსტიტუციო
  სასამართლოს": Civil 254 "(ძალადაკარგულად იქნა ცნობილი 254-ე მუხლის მე-6 ნაწილი) -", Civil 1290 and 1455
  "(ძალადაკარგულია … ნორმატიული შინაარსი …) -". They now go to `court_notes` (`COURT_NOTE_VOID`). Words follow
  the opening word and the line ends in ") -"; "(ძალადაკარგულია - date, №…)" markers are something else.
- **Soviet-era signature blocks**: the 1984 Administrative Offences Code ends with "საქართველოს სსრ უმაღლესი
  საბჭოს პრეზიდიუმის თავმჯდომარე პ. გილაშვილი … თბილისი, 1984 წლის 15 დეკემბერი. №161", which was glued to
  Art. 314. Now part of `CLOSING_START`.

## Learned from batch 1 (State Pensions, Funded Pensions, Road Traffic, Aliens, Enforcement, Constitution; 2026-12-01)
| law_id | matsne ID | number | adopted | type | versions | newest version |
|---|---|---|---|---|---|---|
| constitution | 30346 | 786 | 24/08/1995 | საქართველოს რესპუბლიკის კონსტიტუციური კანონი | 37 | 29/06/2020 |
| state-pensions | 27946 | 2442 | 23/12/2005 | საქართველოს კანონი | 31 | 28/04/2026 |
| funded-pensions | 4280127 | 3303-რს | 21/07/2018 | საქართველოს კანონი | 14 | 16/09/2026 |
| road-traffic | 2169396 | 1830-რს | 24/12/2013 | საქართველოს კანონი | 37 | 25/06/2026 |
| aliens | 2278806 | 2045-IIს | 05/03/2014 | საქართველოს კანონი | 24 | 25/06/2026 |
| enforcement | 18442 | 1908 | 16/04/1999 | საქართველოს კანონი | 135 | 10/11/2026 |

- **"ძალის დაკარგვის" also occurs in law text** (Constitution: "…ძალის დაკარგვის სხვა, გვიანდელ ვადას"). A law that
  really lost force has the header field "ძალის დაკარგვის თარიღი 01/10/2010" (seen on the expired 1998 Criminal
  Procedure Code, 31882); `read_meta` now matches that label with its date.
- **The Constitution's type is "საქართველოს რესპუბლიკის კონსტიტუციური კანონი"**, number 786 (adopted 24/08/1995); it
  passes check 1's "კანონი" rule as is.
- **Splitting a block where a footnote may start must rejoin exactly**: "„საქართველოს 2012 წლის … შესახებ“" inside a
  sentence was split before "საქართველოს 2012 წლის" and rejoined with a space ("„ საქართველოს", State Pensions 22).
- **A footnote can end in a comma**: "… №2713 - ვებგვერდი, 29.06.2018წ," (Road Traffic 62).
- **A repealed marker can be misspelled**: Enforcement 95's title is "(ამოღებული" (HTML and PDF). Accepted only as the
  whole bracketed title.
- **Superscripts can repeat across a PDF page break as a line of several numbers**: "13 13" at the foot of page 68,
  then "მუხლი 90¹³. … VII¹³ თავით" at the top of page 69 (Enforcement). Dropped when each number is a superscript of
  that first line.
- matsne's own typos kept as published (`quality/source-typos.json`): Latin "X" as the multiplication sign in
  Road Traffic 19 ("0,175 მX0,115 მ"); "თავისუფლდება :" in Enforcement 38.

## Learned from the Criminal Code (batch 2; 2026-12-02)
| law_id | matsne ID | number | adopted | type | versions | newest version |
|---|---|---|---|---|---|---|
| criminal-code | 16426 | 2287 | 22/07/1999 | საქართველოს კანონი | 297 | 25/06/2026 |

- **Footnotes can be misspelled by matsne**: "საქართველს 2006 წლის …" (Art. 43, 381) and "საკონსტიტუციო საამართლოს"
  (Art. 171). The footnote patterns accept exactly these two misspellings.
- **A case-number list can contain a space**: "განჩინება №3/2/771,775,776, 777,786,787,788 – ვებგვერდი, …" (Art. 273).
- **A Constitutional Court note and its citation can share one line**: "(ძალადაკარგულად იქნა ცნობილი …) - საქართველოს
  საკონსტიტუციო … ვებგვერდი, 19.07.2021წ." (Art. 171). Split into the court note and the footnote.
- **A removed part can lack its dot**: "7 (ამოღებულია - 01.06.2017, №944)." (Art. 72).
- **U+2011 (non-breaking hyphen)** in "მე‑3" (Art. 59); `clean()` turns it into "-".
- **A bare chapter heading can take its title from an unusual paragraph**: "თავი XXXV" + a centered bold
  "კიბერდანაშაული" (no `tavisataurixml` class); "კარი მეხუთე" + `<p class="tavixml">(ამოღებულია)</p>` without a link.
- **The PDF can print a superscript at full size, only raised** (5 pt): "377" + raised "1" (Art. 377¹). Read as a
  superscript when a digit sits >3 pt higher, right after a number. The same rule settled one doubtful space in Admin
  Offences 239 ("157¹ –157⁴" -> "157¹–157⁴").

## Learned from the Criminal Procedure Code (batch 2; 2026-12-02)
| law_id | matsne ID | number | adopted | type | versions | newest version |
|---|---|---|---|---|---|---|
| criminal-procedure | 90034 | 1772 | 09/10/2009 | საქართველოს კანონი | 180 | 28/10/2026 |

- **Annotation links can sit in an article's heading paragraph** ("მუხლი 38. … `<a class="urlWithAnnotation">#</a>`",
  ECHR guides, case law): they belong to the article that heading opens. Links are now filed after their paragraph
  is read (195 links; earlier laws had none in headings).
- **An annotation's label and URL can be swapped** (label "http://hudoc…", link a case name: Art. 15; also
  Constitution 11), **lack the scheme** ("hudoc.echr.coe.int/eng?i=001-76307", Art. 4) or **end in a space**.
- **A removed part can end in ".."**: "10. (ამოღებულია - 20.03.2020, №5862).." (Art. 114).
- **A part number can lack the space after its dot**: "3.ოჯახის წევრი" (Art. 3), "3.(ამოღებულია …)" (Art. 53).
- **Law numbers mix scripts by design**: "№76-Iს" (Roman numeral + Georgian suffix, Art. 332¹); check 7 accepts them.

## Learned from the Civil Procedure Code (batch 2; 2026-12-04)
| law_id | matsne ID | number | adopted | type | versions | newest version |
|---|---|---|---|---|---|---|
| civil-procedure | 29962 | 1106 | 14/11/1997 | საქართველოს კანონი | 179 | 24/06/2026 |

- **Constitutional Court notes come in more wordings** than "(არაკონსტიტუციურად …)" / "(ძალადაკარგულად იქნა ცნობილი …) -":
  the voided text first ("(191-ე მუხლის მე-3 ნაწილი ძალადაკარგულად იქნა ცნობილი) -", Criminal Procedure 191), no dash
  (159), after a sentence on the same line (Civil Procedure 271), and **over several paragraphs** with lettered items
  ("(ძალადაკარგულად იქნა ცნობილი:" … ") -", Criminal Procedure 313; Civil Procedure 426, whose last line also carries the
  citation). Recognized by the Court's wording inside a balanced bracket; check 6 fails on that wording left in text.
- **More court citations**: "… სასამართლოს პირველი კოლეგიის …" (also Enforcement 2¹), "… განმწესრიგებელი სხდომის … საოქმო
  ჩანაწერი №1/7/681", and matsne's misspelling "საკონსტიტუციოს სასამართლოს" (212).
- **A line break inside a superscript** ("<sup>…\n1</sup>", heading 81¹) is not a space; one after the digits can be
  ("144<sup>3\n</sup>მუხლებით"). Fixing this also fixed "339 1", "3 1.", "175 2" in the Criminal Code.
- **Annotation links in a chapter title** ("თავი IV" + "სასამართლოს შემადგენლობა. აცილება #") are the chapter's: kept in
  law.json `chapter_annotations` (51).
- **`zogadinacilixml` paragraphs are sections of the whole code**: "ზოგადი ნაწილი"/"კერძო ნაწილი" (Criminal Code, Criminal
  Procedure) and "… გარდამავალი და დასკვნითი დებულებანი" (before Art. 433); now the top of an article's place.
- matsne's own typo kept as published: English quotes “…” in Art. 153.

## Learned from the General Administrative Code (batch 2; 2026-12-04)
| law_id | matsne ID | number | adopted | type | versions | newest version |
|---|---|---|---|---|---|---|
| general-admin-code | 16270 | 2181 | 25/06/1999 | საქართველოს კანონი | 46 | 17/12/2025 |

- **Law text can start like a signature**: Art. 160 begins "საქართველოს პრეზიდენტი და საქართველოს პრემიერ-მინისტრი
  უფლებამოსილი არიან …" and was taken for the closing signature, cutting off Arts. 160–220 (the PDF cross-check caught
  it: 175 articles in HTML, 235 in PDF). A signature line (`CLOSING_START`) must now be short: title and a name.
- matsne's own numbering kept as published: "2 აცილების …" without a dot (Art. 93); parts 1–4, 6, 7 (Art. 165).

## Still to look at (when the parser meets them)
- Tables (Tax Code has 406 table rows).
- Repealed articles (ძალადაკარგულია) and removed parts (ამოღებულია): exact wording and layout.
- Constitutional Court notes (purple text in the FAQ; no color seen yet).
