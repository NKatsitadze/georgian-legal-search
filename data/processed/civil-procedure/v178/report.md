# Quality report: საქართველოს სამოქალაქო საპროცესო კოდექსი

- Source: matsne.gov.ge document 29962, version 178 (consolidated 24/06/2026), parser 0.1.5
- **Automatic checks: ALL PASSED**; eye check: not done yet

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს კანონი №1106, version 178 of 179 (24/06/2026) |
| 2 | HTML and PDF copies agree | ✅ pass | 644 articles in HTML, 644 in PDF; 0 with different text (PDF: 146 pages, 3 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–452, 192 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 583,632 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 586 in force, 58 repealed, 0 not yet in force; 47 removed parts; 0 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 1064 footnotes and 47 removed items moved out of the article text; 15 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 1 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 697 chunks; tokens median 217, max 508 (limit 512); 66 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | first version: nothing to compare |
| 10 | Checked by eye (manual) | ⏳ waiting | 10 sample articles listed in quality/eye-check/civil-procedure-v178.md; waiting for a person to check |

## 2. HTML and PDF copies agree

- same letters and digits, superscript placement differs in the PDF (allowed, added to the eye check): ['271']

## 3. No gaps in numbering

- placed out of numeric order in the document (allowed): ['356¹']
- flagged for the eye check: Art. 356⁶: the text ends without punctuation: check the last sentence is complete and nothing (a note, a heading) is glued on
- flagged for the eye check: Art. 408: the text ends without punctuation: check the last sentence is complete and nothing (a note, a heading) is glued on

## 5. Status markers

- repealed: 43, 56, 179, 185, 187⁸, 187⁹, 202, 247, 255, 258, 302, 303, 304, 305, 306, 307, 308, 309, 309⁵, 313¹, 322, 323, 324, 325, 326, 327, 342, 343, 344, 345, 346, 347, 348, 357, 358, 359, 360, 361, 362, 363, 356²⁵, 356²⁶, 356²⁷, 356²⁸, 356²⁹, 356³⁰, 356³¹, 356³², 356³³, 356³⁴, 356³⁵, 356³⁶, 356³⁷, 395, 433¹, 437, 438, 452

## 7. Clean characters

- Art. 153: known source spacing kept as published: «მოწმე უპასუხებს: “დიახ, ვადასტურებ”.»

## Doubtful spaces (decided with the PDF)

- dropped at edge: 3024
- kept (space in PDF): 48
- already spaced: 371
- removed (no space in PDF): 72
- removed (next to punctuation): 61
- kept (PDF can't tell): 8

## Notes

Headings found without matsne's heading link (recognized by their text):

- მუხლი 289. ოქმის შედგენისა და გაფორმების წესი
- სამოქალაქო საპროცესო კოდექსის გარდამავალი და დასკვნითი დებულებანი
- მუხლი 434^1. ამ კოდექსიდან გამომდინარე მისაღები ნორმატიული აქტი
