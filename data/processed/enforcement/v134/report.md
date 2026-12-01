# Quality report: სააღსრულებო წარმოებათა შესახებ

- Source: matsne.gov.ge document 18442, version 134 (consolidated 10/11/2026), parser 0.1.2
- **Automatic checks: ALL PASSED**; eye check: not done yet

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს კანონი №1908, version 134 of 135 (10/11/2026) |
| 2 | HTML and PDF copies agree | ✅ pass | 230 articles in HTML, 230 in PDF; 0 with different text (PDF: 82 pages, 8 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–114, 116 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 341,802 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 164 in force, 66 repealed, 0 not yet in force; 47 removed parts; 0 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 885 footnotes and 47 removed items moved out of the article text; 4 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 1 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 243 chunks; tokens median 317, max 508 (limit 512); 48 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | first version: nothing to compare |
| 10 | Checked by eye (manual) | ⏳ waiting | 10 sample articles listed in quality/eye-check/enforcement-v134.md; waiting for a person to check |

## 2. HTML and PDF copies agree

- same letters and digits, superscript placement differs in the PDF (allowed, added to the eye check): ['14⁹', '14¹⁵', '25']

## 3. No gaps in numbering

- flagged for the eye check: Art. 2¹: the text ends without punctuation: check the last sentence is complete and nothing (a note, a heading) is glued on
- flagged for the eye check: Art. 90¹: the text ends without punctuation: check the last sentence is complete and nothing (a note, a heading) is glued on

## 5. Status markers

- repealed: 6, 7, 8, 9, 10, 11, 12, 13, 14, 14¹, 14², 14³, 14⁴, 14⁵, 16, 17¹, 26, 28, 33, 37, 41, 43, 46, 51, 65, 67, 68, 72, 73, 74, 76¹, 77, 88, 90, 90⁵, 92, 92¹, 92², 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 109¹, 109², 109³, 109⁴, 109⁵, 109⁶, 109⁷, 110, 111, 112, 113¹

## 7. Clean characters

- Art. 38: known source spacing kept as published: «თავისუფლდება :»

## Doubtful spaces (decided with the PDF)

- dropped at edge: 1991
- already spaced: 186
- removed (no space in PDF): 16
- removed (next to punctuation): 50
- kept (space in PDF): 3

## Notes

Headings found without matsne's heading link (recognized by their text):

- მუხლი 91^16. ფაქტების კონსტატაცია საჯარო ადგილებში
