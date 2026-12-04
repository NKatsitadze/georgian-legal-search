# Quality report: საქართველოს ზოგადი ადმინისტრაციული კოდექსი

- Source: matsne.gov.ge document 16270, version 45 (consolidated 17/12/2025), parser 0.1.6
- **Automatic checks: ALL PASSED**; eye check: not done yet

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს კანონი №2181, version 45 of 46 (17/12/2025) |
| 2 | HTML and PDF copies agree | ✅ pass | 235 articles in HTML, 235 in PDF; 0 with different text (PDF: 43 pages, 2 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–220, 15 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 167,915 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 185 in force, 50 repealed, 0 not yet in force; 10 removed parts; 0 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 298 footnotes and 10 removed items moved out of the article text; 0 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 0 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 192 chunks; tokens median 159, max 504 (limit 512); 6 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | first version: nothing to compare |
| 10 | Checked by eye (manual) | ⏳ waiting | 10 sample articles listed in quality/eye-check/general-admin-code-v45.md; waiting for a person to check |

## 3. No gaps in numbering

- flagged for the eye check: Art. 93: numbered parts look off (missing [2]): compare the parts with matsne
- flagged for the eye check: Art. 165: numbered parts look off (missing [5]): compare the parts with matsne

## 5. Status markers

- repealed: 39, 43, 45, 46, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 205, 206, 210, 211, 212, 213, 214, 215, 216, 217

## Doubtful spaces (decided with the PDF)

- dropped at edge: 1262
- already spaced: 87
- removed (no space in PDF): 18
- kept (space in PDF): 44
- kept (PDF can't tell): 5
- removed (next to punctuation): 16
