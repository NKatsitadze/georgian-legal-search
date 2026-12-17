# Quality report: საქართველოს საგადასახადო კოდექსი

- Source: matsne.gov.ge document 1043717, version 249 (consolidated 10/12/2026), parser 0.1.6
- **Automatic checks: ALL PASSED**; eye check: not done yet

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს კანონი №3591, version 249 of 250 (10/12/2026) |
| 2 | HTML and PDF copies agree | ✅ pass | 369 articles in HTML, 368 in PDF; 0 with different text (PDF: 212 pages, 5 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–310, 59 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 877,122 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 305 in force, 63 repealed, 1 not yet in force; 168 removed parts; 5 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 1430 footnotes and 168 removed items moved out of the article text; 0 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 0 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 641 chunks; tokens median 438, max 508 (limit 512); 116 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | 1 added, 0 changed, 0 removed |
| 10 | Checked by eye (manual) | ⏳ waiting | 10 sample articles listed in quality/eye-check/tax-code-v249.md; waiting for a person to check |

## 2. HTML and PDF copies agree

- tables with the same characters in a different reading order (allowed): ['101', '111', '188', '188¹', '197', '204']
- same letters and digits, superscript placement differs in the PDF (allowed, added to the eye check): ['192', '309']

## 3. No gaps in numbering

- flagged for the eye check: Art. 16: the text ends without punctuation: check the last sentence is complete and nothing (a note, a heading) is glued on
- flagged for the eye check: Art. 275: the text ends without punctuation: check the last sentence is complete and nothing (a note, a heading) is glued on

## 5. Status markers

- repealed: 17, 24, 26, 26², 40, 42, 45, 74, 75, 76, 77, 78, 81¹, 114, 123, 133, 133¹, 207, 207¹, 208, 209, 210, 211, 212, 213, 214, 214¹, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 224¹, 225, 226, 226¹, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 245, 247, 251, 266, 284, 285, 287, 289, 290, 290¹, 290²
- pending: Art. 23² from 2027-02-01
- pending: Art. 39 from 2030-01-01
- pending: Art. 70 from 2027-01-01
- pending: Art. 70 from 2027-01-01
- pending: Art. 309 from 2027-02-01

## 9. Changes since the previous version explained

- added: ['tax-code:23.2']
- changed: []

## Doubtful spaces (decided with the PDF)

- dropped at edge: 4804
- removed (no space in PDF): 210
- already spaced: 1181
- removed (next to punctuation): 99
- kept (PDF can't tell): 7
- kept (space in PDF): 1

## Notes

Headings found without matsne's heading link (recognized by their text):

- მუხლი 8. ტერმინთა განმარტება
- მუხლი 9. ეკონომიკური საქმიანობა
- მუხლი 144. შემოსავლები და გამოქვითვები გრძელვადიანი კონტრაქტების მიხედვით
- მუხლი 150. იურიდიული პირის ლიკვიდაცია
- კარი VI
- თავი XXI
- თავი XXII
- თავი XXIII
- თავი XXIII^1
- თავი XXIII^2
- თავი XXIV
- თავი XXIV^1
- თავი XXV
- თავი XXVI
