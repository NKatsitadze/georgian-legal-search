# Quality report: საქართველოს სისხლის სამართლის კოდექსი

- Source: matsne.gov.ge document 16426, version 298 (consolidated 10/12/2026), parser 0.1.6
- **Automatic checks: ALL PASSED**; eye check: not done yet

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს კანონი №2287, version 298 of 299 (10/12/2026) |
| 2 | HTML and PDF copies agree | ✅ pass | 583 articles in HTML, 581 in PDF; 0 with different text (PDF: 168 pages, 9 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–415, 168 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 641,695 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 529 in force, 52 repealed, 2 not yet in force; 27 removed parts; 4 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 1593 footnotes and 27 removed items moved out of the article text; 5 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 0 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 606 chunks; tokens median 245, max 508 (limit 512); 65 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | 2 added, 0 changed, 0 removed |
| 10 | Checked by eye (manual) | ⏳ waiting | 10 sample articles listed in quality/eye-check/criminal-code-v298.md; waiting for a person to check |

## 2. HTML and PDF copies agree

- same letters and digits, superscript placement differs in the PDF (allowed, added to the eye check): ['42', '319¹']

## 5. Status markers

- repealed: 47, 48, 49, 60, 69, 80, 81, 82, 83, 84, 85, 86, 86¹, 87, 88, 89, 89¹, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 119, 125, 148, 182¹, 184, 195, 200³, 200⁴, 204, 209, 219¹, 265, 273¹, 274, 307, 336, 371¹
- pending: Art. 195¹ from 2030-01-01
- pending: Art. 207² from 2027-03-31
- pending: Art. 258¹ from 2027-01-02
- pending: Art. 360² from 2027-01-02

## 9. Changes since the previous version explained

- added: ['criminal-code:258.1', 'criminal-code:360.2']
- changed: []

## Doubtful spaces (decided with the PDF)

- dropped at edge: 4160
- already spaced: 1338
- removed (no space in PDF): 123
- removed (next to punctuation): 49
- kept (space in PDF): 31
- kept (PDF can't tell): 33

## Notes

Headings found without matsne's heading link (recognized by their text):

- მუხლი 330^2. წვრთნის ჩატარება და ინსტრუქტაჟის გაწევა ტერორისტულისაქმიანობის განხ
