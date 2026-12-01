# Quality report: საგზაო მოძრაობის შესახებ

- Source: matsne.gov.ge document 2169396, version 36 (consolidated 25/06/2026), parser 0.1.2
- **Automatic checks: ALL PASSED**; eye check: not done yet

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს კანონი №1830-რს, version 36 of 37 (25/06/2026) |
| 2 | HTML and PDF copies agree | ✅ pass | 69 articles in HTML, 69 in PDF; 0 with different text (PDF: 80 pages, 0 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–64, 5 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 251,890 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 69 in force, 0 repealed, 0 not yet in force; 2 removed parts; 0 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 88 footnotes and 2 removed items moved out of the article text; 0 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 1 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 201 chunks; tokens median 431, max 507 (limit 512); 43 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | first version: nothing to compare |
| 10 | Checked by eye (manual) | ⏳ waiting | 10 sample articles listed in quality/eye-check/road-traffic-v36.md; waiting for a person to check |

## 3. No gaps in numbering

- flagged for the eye check: Art. 41: numbered parts look off (missing [5]): compare the parts with matsne
- flagged for the eye check: Art. 48: the text ends without punctuation: check the last sentence is complete and nothing (a note, a heading) is glued on

## 5. Status markers

- repealed: 

## 7. Clean characters

- Art. 19: known source typo kept as published: «მX0,115» (Latin capital 'X' used as the multiplication sign in matsne's text (HTML and PDF: '0,175 მX0,115 მ'); kept as published)

## Doubtful spaces (decided with the PDF)

- dropped at edge: 1051
- removed (no space in PDF): 2
