# Quality report: საქართველოს კონსტიტუცია

- Source: matsne.gov.ge document 30346, version 36 (consolidated 29/06/2020), parser 0.1.2
- **Automatic checks: ALL PASSED**; eye check: not done yet

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს რესპუბლიკის კონსტიტუციური კანონი №786, version 36 of 37 (29/06/2020) |
| 2 | HTML and PDF copies agree | ✅ pass | 78 articles in HTML, 78 in PDF; 0 with different text (PDF: 23 pages, 0 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–78, 0 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 101,275 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 78 in force, 0 repealed, 0 not yet in force; 0 removed parts; 0 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 156 footnotes and 0 removed items moved out of the article text; 0 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 0 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 87 chunks; tokens median 219, max 505 (limit 512); 9 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | first version: nothing to compare |
| 10 | Checked by eye (manual) | ⏳ waiting | 10 sample articles listed in quality/eye-check/constitution-v36.md; waiting for a person to check |

## 3. No gaps in numbering

- flagged for the eye check: Art. 78: the text ends without punctuation: check the last sentence is complete and nothing (a note, a heading) is glued on

## 5. Status markers

- repealed: 

## Doubtful spaces (decided with the PDF)

- dropped at edge: 320
- already spaced: 7
- removed (no space in PDF): 1
