# Quality report: სახელმწიფო პენსიის შესახებ

- Source: matsne.gov.ge document 27946, version 30 (consolidated 28/04/2026), parser 0.1.2
- **Automatic checks: ALL PASSED**; eye check: not done yet

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს კანონი №2442, version 30 of 31 (28/04/2026) |
| 2 | HTML and PDF copies agree | ✅ pass | 30 articles in HTML, 30 in PDF; 0 with different text (PDF: 7 pages, 0 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–29, 1 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 23,548 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 22 in force, 8 repealed, 0 not yet in force; 4 removed parts; 0 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 62 footnotes and 4 removed items moved out of the article text; 0 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 0 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 25 chunks; tokens median 167, max 485 (limit 512); 3 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | first version: nothing to compare |
| 10 | Checked by eye (manual) | ⏳ waiting | 10 sample articles listed in quality/eye-check/state-pensions-v30.md; waiting for a person to check |

## 5. Status markers

- repealed: 6, 8, 9, 11, 20, 23, 26, 27

## Doubtful spaces (decided with the PDF)

- dropped at edge: 177
- already spaced: 30
- removed (no space in PDF): 6
- kept (space in PDF): 1
- removed (next to punctuation): 1
