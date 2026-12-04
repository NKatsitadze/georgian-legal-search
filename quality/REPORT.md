# Quality report: Georgian laws dataset v0

Generated 2026-12-04 by `uv run python -m legal_ai.quality_report` from the builds in
`data/processed/`. Each law also has its own detailed report (`data/processed/<law>/v<n>/report.md`).

## Result

**All 10 checks pass for all 17 laws.** 5,703 articles (4,973 in force, 710 repealed, 20 that exist only as future text), 75 blocks of text not yet in force, 6,587 search chunks.

| law | matsne ID | version used | consolidated | articles | in force | repealed | future only | pending blocks | removed parts | footnotes | chunks | checks |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| labor-code | 1155567 | 29 of 0–29 | 16/09/2026 | 93 | 88 | 5 | 0 | 0 | 5 | 120 | 111 | 10/10 |
| tax-code | 1043717 | 248 of 0–248 | 28/10/2026 | 368 | 305 | 63 | 0 | 3 | 168 | 1,428 | 637 | 10/10 |
| civil-code | 31702 | 140 of 0–140 | 25/06/2026 | 1,598 | 1,413 | 185 | 0 | 20 | 18 | 871 | 1,467 | 10/10 |
| admin-offences-code | 28216 | 643 of 0–643 | 25/11/2026 | 853 | 653 | 181 | 19 | 49 | 117 | 3,835 | 1,031 | 10/10 |
| consumer-rights | 5420598 | 3 of 0–3 | 15/12/2023 | 39 | 39 | 0 | 0 | 0 | 0 | 8 | 64 | 10/10 |
| personal-data | 5827307 | 9 of 0–9 | 10/06/2026 | 90 | 82 | 8 | 0 | 0 | 0 | 49 | 134 | 10/10 |
| entrepreneurs | 5230186 | 13 of 0–13 | 26/11/2025 | 256 | 256 | 0 | 0 | 0 | 0 | 26 | 323 | 10/10 |
| state-pensions | 27946 | 30 of 0–30 | 28/04/2026 | 30 | 22 | 8 | 0 | 0 | 4 | 62 | 25 | 10/10 |
| funded-pensions | 4280127 | 13 of 0–13 | 16/09/2026 | 60 | 50 | 9 | 1 | 1 | 21 | 112 | 111 | 10/10 |
| road-traffic | 2169396 | 36 of 0–36 | 25/06/2026 | 69 | 69 | 0 | 0 | 0 | 2 | 88 | 201 | 10/10 |
| aliens | 2278806 | 23 of 0–23 | 25/06/2026 | 98 | 97 | 1 | 0 | 0 | 9 | 159 | 153 | 10/10 |
| enforcement | 18442 | 134 of 0–134 | 10/11/2026 | 230 | 164 | 66 | 0 | 0 | 47 | 886 | 243 | 10/10 |
| constitution | 30346 | 36 of 0–36 | 29/06/2020 | 78 | 78 | 0 | 0 | 0 | 0 | 156 | 87 | 10/10 |
| criminal-code | 16426 | 296 of 0–296 | 25/06/2026 | 580 | 528 | 52 | 0 | 2 | 27 | 1,590 | 603 | 10/10 |
| criminal-procedure | 90034 | 179 of 0–179 | 28/10/2026 | 382 | 358 | 24 | 0 | 0 | 53 | 735 | 508 | 10/10 |
| civil-procedure | 29962 | 178 of 0–178 | 24/06/2026 | 644 | 586 | 58 | 0 | 0 | 47 | 1,064 | 697 | 10/10 |
| general-admin-code | 16270 | 45 of 0–45 | 17/12/2025 | 235 | 185 | 50 | 0 | 0 | 10 | 298 | 192 | 10/10 |
| **total** | | | | **5,703** | **4,973** | **710** | **20** | **75** | **528** | **11,487** | **6,587** | |

All files were downloaded from matsne.gov.ge on 2026-11-24. "Future only" articles have no text in force yet; their future text is in `pending`. "Footnotes" are the notes naming the amending laws, kept out of the article text.

## The checks, across all laws

| # | check | result per law |
|---|---|---|
| 1 | Right document | labor-code: ✅; tax-code: ✅; civil-code: ✅; admin-offences-code: ✅; consumer-rights: ✅; personal-data: ✅; entrepreneurs: ✅; state-pensions: ✅; funded-pensions: ✅; road-traffic: ✅; aliens: ✅; enforcement: ✅; constitution: ✅; criminal-code: ✅; criminal-procedure: ✅; civil-procedure: ✅; general-admin-code: ✅ |
| 2 | HTML and PDF copies agree | labor-code: ✅; tax-code: ✅; civil-code: ✅; admin-offences-code: ✅; consumer-rights: ✅; personal-data: ✅; entrepreneurs: ✅; state-pensions: ✅; funded-pensions: ✅; road-traffic: ✅; aliens: ✅; enforcement: ✅; constitution: ✅; criminal-code: ✅; criminal-procedure: ✅; civil-procedure: ✅; general-admin-code: ✅ |
| 3 | No gaps in numbering | labor-code: ✅; tax-code: ✅; civil-code: ✅; admin-offences-code: ✅; consumer-rights: ✅; personal-data: ✅; entrepreneurs: ✅; state-pensions: ✅; funded-pensions: ✅; road-traffic: ✅; aliens: ✅; enforcement: ✅; constitution: ✅; criminal-code: ✅; criminal-procedure: ✅; civil-procedure: ✅; general-admin-code: ✅ |
| 4 | Nothing lost | labor-code: ✅; tax-code: ✅; civil-code: ✅; admin-offences-code: ✅; consumer-rights: ✅; personal-data: ✅; entrepreneurs: ✅; state-pensions: ✅; funded-pensions: ✅; road-traffic: ✅; aliens: ✅; enforcement: ✅; constitution: ✅; criminal-code: ✅; criminal-procedure: ✅; civil-procedure: ✅; general-admin-code: ✅ |
| 5 | Status markers | labor-code: ✅; tax-code: ✅; civil-code: ✅; admin-offences-code: ✅; consumer-rights: ✅; personal-data: ✅; entrepreneurs: ✅; state-pensions: ✅; funded-pensions: ✅; road-traffic: ✅; aliens: ✅; enforcement: ✅; constitution: ✅; criminal-code: ✅; criminal-procedure: ✅; civil-procedure: ✅; general-admin-code: ✅ |
| 6 | Footnotes and removed items separated | labor-code: ✅; tax-code: ✅; civil-code: ✅; admin-offences-code: ✅; consumer-rights: ✅; personal-data: ✅; entrepreneurs: ✅; state-pensions: ✅; funded-pensions: ✅; road-traffic: ✅; aliens: ✅; enforcement: ✅; constitution: ✅; criminal-code: ✅; criminal-procedure: ✅; civil-procedure: ✅; general-admin-code: ✅ |
| 7 | Clean characters | labor-code: ✅; tax-code: ✅; civil-code: ✅; admin-offences-code: ✅; consumer-rights: ✅; personal-data: ✅; entrepreneurs: ✅; state-pensions: ✅; funded-pensions: ✅; road-traffic: ✅; aliens: ✅; enforcement: ✅; constitution: ✅; criminal-code: ✅; criminal-procedure: ✅; civil-procedure: ✅; general-admin-code: ✅ |
| 8 | Chunks fit the search model | labor-code: ✅; tax-code: ✅; civil-code: ✅; admin-offences-code: ✅; consumer-rights: ✅; personal-data: ✅; entrepreneurs: ✅; state-pensions: ✅; funded-pensions: ✅; road-traffic: ✅; aliens: ✅; enforcement: ✅; constitution: ✅; criminal-code: ✅; criminal-procedure: ✅; civil-procedure: ✅; general-admin-code: ✅ |
| 9 | Changes since the previous version explained | labor-code: ✅; tax-code: ✅; civil-code: ✅; admin-offences-code: ✅; consumer-rights: ✅; personal-data: ✅; entrepreneurs: ✅; state-pensions: ✅; funded-pensions: ✅; road-traffic: ✅; aliens: ✅; enforcement: ✅; constitution: ✅; criminal-code: ✅; criminal-procedure: ✅; civil-procedure: ✅; general-admin-code: ✅ |
| 10 | Checked by eye (manual) | labor-code: ✅; tax-code: ✅; civil-code: ✅; admin-offences-code: ✅; consumer-rights: ✅; personal-data: ✅; entrepreneurs: ✅; state-pensions: ✅; funded-pensions: ✅; road-traffic: ✅; aliens: ✅; enforcement: ✅; constitution: ✅; criminal-code: ✅; criminal-procedure: ✅; civil-procedure: ✅; general-admin-code: ✅ |

What the main checks mean in practice:

- **HTML and PDF agree (2).** Each law's web page and its PDF (same version) are read by two separate readers. Every article must exist in both, with the same letters and digits. Results:
  - labor-code: 93 articles in HTML, 93 in PDF; 0 with different text (PDF: 42 pages, 2 page-break repeats removed)
  - tax-code: 368 articles in HTML, 368 in PDF; 0 with different text (PDF: 211 pages, 5 page-break repeats removed)
  - civil-code: 1598 articles in HTML, 1598 in PDF; 0 with different text (PDF: 200 pages, 3 page-break repeats removed)
  - admin-offences-code: 853 articles in HTML, 846 in PDF; 0 with different text (PDF: 305 pages, 18 page-break repeats removed)
  - consumer-rights: 39 articles in HTML, 39 in PDF; 0 with different text (PDF: 25 pages, 0 page-break repeats removed)
  - personal-data: 90 articles in HTML, 90 in PDF; 0 with different text (PDF: 56 pages, 0 page-break repeats removed)
  - entrepreneurs: 256 articles in HTML, 256 in PDF; 0 with different text (PDF: 102 pages, 1 page-break repeats removed)
  - state-pensions: 30 articles in HTML, 30 in PDF; 0 with different text (PDF: 7 pages, 0 page-break repeats removed)
  - funded-pensions: 60 articles in HTML, 59 in PDF; 0 with different text (PDF: 51 pages, 0 page-break repeats removed)
  - road-traffic: 69 articles in HTML, 69 in PDF; 0 with different text (PDF: 80 pages, 0 page-break repeats removed)
  - aliens: 98 articles in HTML, 98 in PDF; 0 with different text (PDF: 58 pages, 0 page-break repeats removed)
  - enforcement: 230 articles in HTML, 230 in PDF; 0 with different text (PDF: 82 pages, 8 page-break repeats removed)
  - constitution: 78 articles in HTML, 78 in PDF; 0 with different text (PDF: 23 pages, 0 page-break repeats removed)
  - criminal-code: 580 articles in HTML, 580 in PDF; 0 with different text (PDF: 167 pages, 6 page-break repeats removed)
  - criminal-procedure: 382 articles in HTML, 382 in PDF; 0 with different text (PDF: 134 pages, 4 page-break repeats removed)
  - civil-procedure: 644 articles in HTML, 644 in PDF; 0 with different text (PDF: 146 pages, 3 page-break repeats removed)
  - general-admin-code: 235 articles in HTML, 235 in PDF; 0 with different text (PDF: 43 pages, 2 page-break repeats removed)
  - Articles matched only loosely (same letters and digit counts, but the PDF reader placed a raised digit or a table cell differently): tax-code 6, admin-offences-code 6, enforcement 3, criminal-code 1, criminal-procedure 2, civil-procedure 1. All of them were put into the eye-check sample first.
  - admin-offences-code has 7 fewer articles in the PDF count: new future articles that sit in one bracket with the article before them (e.g. 103³ and 103⁴) are read into that article's span by the PDF reader, and their text is compared there.
  - funded-pensions has 1 fewer articles in the PDF count: new future articles that sit in one bracket with the article before them (e.g. 103³ and 103⁴) are read into that article's span by the PDF reader, and their text is compared there.
- **Nothing lost (4).** Every line of the document body ends up in exactly one field (article text, title, footnotes, removed parts, pending text, closing block):
  - labor-code: 120,187 characters in the body; every line filed in one field; 0 anomalies
  - tax-code: 873,087 characters in the body; every line filed in one field; 0 anomalies
  - civil-code: 726,768 characters in the body; every line filed in one field; 0 anomalies
  - admin-offences-code: 1,288,350 characters in the body; every line filed in one field; 0 anomalies
  - consumer-rights: 76,613 characters in the body; every line filed in one field; 0 anomalies
  - personal-data: 173,556 characters in the body; every line filed in one field; 0 anomalies
  - entrepreneurs: 329,925 characters in the body; every line filed in one field; 0 anomalies
  - state-pensions: 23,548 characters in the body; every line filed in one field; 0 anomalies
  - funded-pensions: 151,884 characters in the body; every line filed in one field; 0 anomalies
  - road-traffic: 251,890 characters in the body; every line filed in one field; 0 anomalies
  - aliens: 182,936 characters in the body; every line filed in one field; 0 anomalies
  - enforcement: 341,808 characters in the body; every line filed in one field; 0 anomalies
  - constitution: 101,275 characters in the body; every line filed in one field; 0 anomalies
  - criminal-code: 639,200 characters in the body; every line filed in one field; 0 anomalies
  - criminal-procedure: 571,874 characters in the body; every line filed in one field; 0 anomalies
  - civil-procedure: 583,632 characters in the body; every line filed in one field; 0 anomalies
  - general-admin-code: 167,915 characters in the body; every line filed in one field; 0 anomalies
- **Chunks fit the search model (8).** georgian-e5-small reads at most 512 tokens and silently cuts the rest, so every chunk is counted with its own tokenizer, header included. Max per law: labor-code 505, tax-code 508, civil-code 508, admin-offences-code 508, consumer-rights 507, personal-data 507, entrepreneurs 508, state-pensions 485, funded-pensions 508, road-traffic 507, aliens 508, enforcement 508, constitution 505, criminal-code 508, criminal-procedure 507, civil-procedure 508, general-admin-code 504.
- **Changes explained (9)** compares with the previous build. This is the first build of every law, so there is nothing to compare yet; it starts working with the daily updates (Phase 5).

## Eye check (check 10)

Automatic checks compare our text with matsne's own HTML and PDF, so they cannot see a mistake both copies share, a wrong status, or text filed under the wrong article. A person compared sample articles with matsne's page. Samples were picked by risk (pending text, loose PDF matches, repealed, inserted, removed parts, tables, the longest), with random picks only to fill up.

| law | articles checked | result | checked by |
|---|---|---|---|
| labor-code | 20/20 | PASS | Nika, 2026-11-24 (all 20 articles fine, no notes) |
| tax-code | 10/10 | PASS | Nika, 2026-11-24 (10/10 fine, on the review page) |
| civil-code | 10/10 | PASS | Nika, 2026-11-24 (10/10 fine, on the review page; Art. 172 was flagged, then confirmed fine, see its notes) |
| admin-offences-code | 10/10 | PASS | Nika, 2026-12-01 (10/10 fine, on the review page; a quick look, about 9 s per article) |
| consumer-rights | 10/10 | PASS | Nika, 2026-11-24 (10/10 fine, on the review page; quick check, about 1–2 s per article) |
| personal-data | 10/10 | PASS | Nika, 2026-11-24 (10/10 fine, on the review page; quick check, about 3 s per article) |
| entrepreneurs | 10/10 | PASS | Nika, 2026-11-24 (10/10 fine, on the review page; quick check, about 2 s per article) |
| state-pensions | 10/10 | PASS | Nika, 2026-12-01 (10/10 fine, on the review page; a quick look, about 9 s per article) |
| funded-pensions | 10/10 | PASS | Nika, 2026-12-01 (10/10 fine, on the review page; a quick look, about 9 s per article) |
| road-traffic | 10/10 | PASS | Nika, 2026-12-01 (10/10 fine, on the review page; a quick look, about 9 s per article) |
| aliens | 10/10 | PASS | Nika, 2026-12-01 (10/10 fine, on the review page; a quick look, about 9 s per article) |
| enforcement | 10/10 | PASS | Nika, 2026-12-01 (10/10 fine, on the review page; a quick look, about 9 s per article) |
| constitution | 10/10 | PASS | Nika, 2026-12-01 (10/10 fine, on the review page; a quick look, about 9 s per article) |
| criminal-code | 10/10 | PASS | Nika, 2026-12-01 (10/10 fine, on the review page; a quick look, about 5 s per article) |
| criminal-procedure | 10/10 | PASS | Nika, 2026-12-01 (10/10 fine, on the review page; a quick look, about 8 s per article) |
| civil-procedure | 10/10 | PASS | Nika, 2026-12-04 (10/10 fine, on the review page; about 10 s per article, ~20 s on the flagged ones) |
| general-admin-code | 10/10 | PASS | Nika, 2026-12-04 (10/10 fine, on the review page; a quick look, about 5 s per article) |

180 articles in total. The Labor Code (the first law built) had 20 articles, half of them random; the others had 10 each, reviewed on a side-by-side page (matsne's rendering next to ours).

**How thorough:** the review page recorded the time of each verdict. Administrative Offences, Tax and Civil Code got about 5–17 seconds per article; Personal Data about 3 s, Entrepreneurs and Consumer Rights about 1–2 s, which is too fast to compare long articles in full. For those three laws the eye check is a quick look; the automatic HTML-vs-PDF comparison (check 2) is the main evidence.

**Problems reported:** one (Civil Code Art. 172: a removed part listed separately). It was a misunderstanding: matsne shows the same line, and removed parts are kept out of the article text by design. No error was found in the eye checks.

**What the eye check did not cover:** reviewers were told to ignore spacing, so it could not catch the spacing problems fixed after it (see below). 12 reviewed articles changed in that fix (Tax 7, Administrative Offences 4, Civil 1), in whitespace only; letters, numbers, structure and status, which the verdicts were about, are unchanged.

**What the eye check missed:** old-format footnote lines at the end of Administrative Offences articles (see below). Reviewers approved sampled articles that ended with such a line, including a repealed article (Art. 3) whose only text was a 1992 citation: a citation at the end of an article is easy to read as part of it. They were found later, by the agents drafting test questions, and are fixed. Lesson: the sample review checks what it is asked to check; footnote and status rules need automatic checks.

## Errors in the official text

Kept exactly as published, not corrected (listed in `quality/source-typos.json`):

- admin-offences-code version 642, Art. 51²: "მოხსნa": Latin 'a' instead of Georgian 'ა' in matsne's text (HTML and PDF); kept as published, not corrected
- admin-offences-code version 642, Art. 47: "( ამოღებულია )": space before/after punctuation in matsne's own text (HTML and PDF); kept as published
- admin-offences-code version 642, Art. 125³: "შენიშვნა :": space before/after punctuation in matsne's own text (HTML and PDF); kept as published
- admin-offences-code version 642, Art. 238: "ორგანო ( თანამდებობის": space before/after punctuation in matsne's own text (HTML and PDF); kept as published
- admin-offences-code version 642, Art. 239: "13² .": space before/after punctuation in matsne's own text (HTML and PDF); kept as published
- admin-offences-code version 642, Art. 239: "პირები .": space before/after punctuation in matsne's own text (HTML and PDF); kept as published
- road-traffic version 36, Art. 19: "მX0,115": Latin capital 'X' used as the multiplication sign in matsne's text (HTML and PDF: '0,175 მX0,115 მ'); kept as published
- enforcement version 134, Art. 38: "თავისუფლდება :": space before/after punctuation in matsne's own text (HTML and PDF); kept as published
- civil-procedure version 178, Art. 153: "მოწმე უპასუხებს: “დიახ, ვადასტურებ”.": English quotes “…” instead of Georgian „…“ in matsne's text (HTML and PDF); kept as published

## Problems found and fixed while building

Most checks failed at first on some law. The main problems, and what each would have done to the data if unnoticed (details in `docs/matsne-structure.md`):

- An article without matsne's heading link (Labor Code 14¹) was silently merged into the article before it. Caught only by the PDF comparison.
- Small "#" link marks (matsne's annotations) were inside the text in both HTML and PDF, so the letter-only comparison missed them: 20 in the Labor Code. Now removed and kept as metadata, and a character whitelist check fails on any unexpected symbol.
- Word-made HTML puts line breaks inside numbers and words ("№1 58 8"). Each such spot is decided with the PDF.
- Found while writing this report (all fixed, all laws rebuilt and re-embedded): (a) a source-code line break right before punctuation was given a space ("57⁴ , 63"), because the PDF lookup sees only letters and digits and found the space after the comma; (b) table cells joined every styled piece with a space ("ცოცხალი , ანუ", "(G allus") and kept line breaks inside rows. The table check compares characters without spaces, so it could not see either; (c) a line break at the edge of a text piece ("ა )") was not treated as doubtful. Together 1,081 wrong spaces (Tax 759, Administrative Offences 214, Civil 105, Labor 3): 889 next to punctuation, 192 elsewhere (inside words such as "G allus" and "ხე ლშეკრულების", around hyphens, line breaks inside table rows). Every change was verified to be whitespace only. Check 7 now fails on any space next to punctuation that is not matsne's own.
- Found while drafting test questions (2026-11-25; the drafting agents flagged odd lines in the articles they read; all fixed, all laws rebuilt and re-embedded): (a) 678 footnote lines in older formats (Soviet-era Presidium decrees, the 1992 State Council decree, 1991–1995 laws in the Parliament gazette) were left in the Administrative Offences text, in 327 articles; 87 of them were repealed articles whose text should be empty; (b) footnotes inside future text, and 27 footnotes filed as chapter headings (Personal Data, Entrepreneurs); (c) a Constitutional Court note inside Civil Code Art. 185, now kept in `court_notes`; (d) **three Civil Code articles in force were marked repealed** (289⁵, 918, 1402), because their titles contain the word "ძალადაკარგულად" (declaring something invalid), so they had no search chunks. New checks: footnote-like lines anywhere outside the footnote list fail check 6, and a repealed article with text fails check 5 (which is how (d) was found).
- Footnotes in a dozen formats, and removed items in many shapes, were left in the article text (166 removed items in the Tax Code at first). Wider patterns, plus a check that fails if anything footnote-like or removal-like remains.
- Text not yet in force: one bracket holding several new articles; a new article whose opening "[" matsne left out (found by its yellow highlight); an article that will be repealed in 2030.
- The PDF reader lost or misplaced superscripts (fixed distance, page breaks, footnote-dense pages) and read lines repeated across page breaks twice.
- Structured laws: nested tables were read twice (the signature block appeared twice).

## Known limitations

- Only these 17 laws; no subordinate acts (their consolidated versions are a paid matsne service), no court practice, no Constitutional Court decisions (only the notes matsne attaches to articles, kept in `court_notes`).
- Dates are per **consolidated version of the whole law**, not per article: matsne does not give an effective date for each article. Future dates are stored where matsne states them.
- A consolidated version can lag behind the official publication of an amendment.
- Spacing follows the PDF where it can be decided; elsewhere it follows what a browser shows. Tables are flattened to text, one row per line.
- Cross-references between articles (`cross_refs` in the plan) are not extracted yet.
- The search model's tokenizer reads "3¹" as "31", so searching by an inserted article's number is unreliable with vectors alone (Phase 3 tests keyword search for this).

**matsne.gov.ge is the authoritative source.** This dataset is a convenience copy for search and research; for anything that matters, read the law on matsne.
