# Quality report: საქართველოს სისხლის სამართლის საპროცესო კოდექსი

- Source: matsne.gov.ge document 90034, version 179 (consolidated 28/10/2026), parser 0.1.3
- **Automatic checks: ALL PASSED**; eye check: not done yet

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს კანონი №1772, version 179 of 180 (28/10/2026) |
| 2 | HTML and PDF copies agree | ✅ pass | 382 articles in HTML, 382 in PDF; 0 with different text (PDF: 134 pages, 4 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–333, 49 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 571,871 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 358 in force, 24 repealed, 0 not yet in force; 53 removed parts; 0 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 735 footnotes and 53 removed items moved out of the article text; 17 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 0 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 507 chunks; tokens median 302, max 508 (limit 512); 86 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | first version: nothing to compare |
| 10 | Checked by eye (manual) | ⏳ waiting | 10 sample articles listed in quality/eye-check/criminal-procedure-v179.md; waiting for a person to check |

## 2. HTML and PDF copies agree

- same letters and digits, superscript placement differs in the PDF (allowed, added to the eye check): ['83', '216']

## 5. Status markers

- repealed: 60¹, 69, 84, 116, 139, 140, 141, 142, 143, 182¹, 201, 254, 315, 316, 317, 318, 319, 320, 321, 322, 323, 324, 331, 332²

## Doubtful spaces (decided with the PDF)

- dropped at edge: 1467
- already spaced: 703
- removed (no space in PDF): 128
- removed (next to punctuation): 46
- kept (space in PDF): 2
