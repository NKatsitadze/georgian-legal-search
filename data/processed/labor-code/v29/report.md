# Quality report: საქართველოს შრომის კოდექსი

- Source: matsne.gov.ge document 1155567, version 29 (consolidated 16/09/2026), parser 0.1.0
- **Automatic checks: ALL PASSED**; eye check: passed

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს ორგანული კანონი №4113-რს, version 29 of 30 (16/09/2026) |
| 2 | HTML and PDF copies agree | ✅ pass | 93 articles in HTML, 93 in PDF; 0 with different text (PDF: 42 pages, 2 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–87, 6 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 120,187 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 88 in force, 5 repealed, 0 not yet in force; 5 removed parts; 0 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 120 footnotes and 5 removed items moved out of the article text; 0 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 0 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 111 chunks; tokens median 263, max 505 (limit 512); 20 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | first version: nothing to compare |
| 10 | Checked by eye (manual) | ✅ pass | 20 sample articles listed in quality/eye-check/labor-code-v29.md; done |

## 3. No gaps in numbering

- placed out of numeric order in the document (allowed): ['52¹']

## 5. Status markers

- repealed: 3¹, 52¹, 52², 52³, 52⁴

## Doubtful spaces (decided with the PDF)

- dropped at edge: 716
- already spaced: 52

## Notes

Headings found without matsne's heading link (recognized by their text):

- მუხლი 14^1. შრომითი ურთიერთობის ფარგლებში ბიოლოგიური სქესის ამსახველი შინაარსის 
- მუხლი 75. სახელმწიფო ზედამხედველობა საქართველოს შრომის კანონმდებლობაზე
- მუხლი 76. შრომის ინსპექციის მიერ ადმინისტრაციული სახდელების დაკისრების უფლებამოს
