# Quality report: პერსონალურ მონაცემთა დაცვის შესახებ

- Source: matsne.gov.ge document 5827307, version 9 (consolidated 10/06/2026), parser 0.1.1
- **Automatic checks: ALL PASSED**; eye check: passed

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს კანონი №3144-XIმს-Xმპ, version 9 of 10 (10/06/2026) |
| 2 | HTML and PDF copies agree | ✅ pass | 90 articles in HTML, 90 in PDF; 0 with different text (PDF: 56 pages, 0 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–90, 0 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 173,556 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 82 in force, 8 repealed, 0 not yet in force; 0 removed parts; 0 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 49 footnotes and 0 removed items moved out of the article text; 0 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 0 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 134 chunks; tokens median 425, max 507 (limit 512); 34 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | first version: nothing to compare |
| 10 | Checked by eye (manual) | ✅ pass | 10 sample articles listed in quality/eye-check/personal-data-v9.md; done |

## 5. Status markers

- repealed: 41, 42, 43, 44, 45, 46, 47, 57

## Doubtful spaces (decided with the PDF)

- dropped at edge: 739
