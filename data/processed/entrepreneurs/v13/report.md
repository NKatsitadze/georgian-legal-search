# Quality report: მეწარმეთა შესახებ

- Source: matsne.gov.ge document 5230186, version 13 (consolidated 26/11/2025), parser 0.1.1
- **Automatic checks: ALL PASSED**; eye check: passed

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს კანონი №875-Vრს-Xმპ, version 13 of 14 (26/11/2025) |
| 2 | HTML and PDF copies agree | ✅ pass | 256 articles in HTML, 256 in PDF; 0 with different text (PDF: 102 pages, 1 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–255, 1 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 329,925 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 256 in force, 0 repealed, 0 not yet in force; 0 removed parts; 0 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 26 footnotes and 0 removed items moved out of the article text; 0 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 0 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 323 chunks; tokens median 280, max 508 (limit 512); 48 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | first version: nothing to compare |
| 10 | Checked by eye (manual) | ✅ pass | 10 sample articles listed in quality/eye-check/entrepreneurs-v13.md; done |

## 3. No gaps in numbering

- flagged for the eye check: Art. 5: the text ends without punctuation: check the last sentence is complete and nothing (a note, a heading) is glued on
- flagged for the eye check: Art. 25: the text ends without punctuation: check the last sentence is complete and nothing (a note, a heading) is glued on

## 5. Status markers

- repealed: 

## Doubtful spaces (decided with the PDF)

- dropped at edge: 1854
- already spaced: 2
