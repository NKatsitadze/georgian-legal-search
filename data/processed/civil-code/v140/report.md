# Quality report: საქართველოს სამოქალაქო კოდექსი

- Source: matsne.gov.ge document 31702, version 140 (consolidated 25/06/2026), parser 0.1.1
- **Automatic checks: ALL PASSED**; eye check: passed

| # | check | result | summary |
|---|---|---|---|
| 1 | Right document | ✅ pass | საქართველოს კანონი №786, version 140 of 141 (25/06/2026) |
| 2 | HTML and PDF copies agree | ✅ pass | 1598 articles in HTML, 1598 in PDF; 0 with different text (PDF: 200 pages, 3 page-break repeats removed) |
| 3 | No gaps in numbering | ✅ pass | articles 1–1520, 78 inserted (superscript) |
| 4 | Nothing lost | ✅ pass | 726,768 characters in the body; every line filed in one field; 0 anomalies |
| 5 | Status markers | ✅ pass | 1413 in force, 185 repealed, 0 not yet in force; 18 removed parts; 20 pending blocks |
| 6 | Footnotes and removed items separated | ✅ pass | 871 footnotes and 18 removed items moved out of the article text; 4 Constitutional Court notes kept apart |
| 7 | Clean characters | ✅ pass | NFC, no control/zero-width characters, no mixed-script words, no stray brackets, only expected punctuation, no spaces next to punctuation (text, titles, pending text, removed parts); 0 known source typos |
| 8 | Chunks fit the search model | ✅ pass | 1467 chunks; tokens median 135, max 508 (limit 512); 48 articles split into several chunks |
| 9 | Changes since the previous version explained | ✅ pass | first version: nothing to compare |
| 10 | Checked by eye (manual) | ✅ pass | 10 sample articles listed in quality/eye-check/civil-code-v140.md; done |

## 3. No gaps in numbering

- flagged for the eye check: Art. 904: numbered parts look off (missing [1]): compare the parts with matsne

## 5. Status markers

- repealed: 30, 33¹, 34, 38¹, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 169, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 277, 313, 314, 315, 336, 384, 869, 929, 1018, 1019, 1020, 1021, 1022, 1023, 1024, 1025, 1026, 1027, 1028, 1029, 1030, 1031, 1032, 1033, 1034, 1035, 1036, 1037, 1038, 1039, 1040, 1041, 1042, 1043, 1044, 1045, 1046, 1047, 1048, 1049, 1050, 1051, 1052, 1053, 1054, 1055, 1056, 1057, 1058, 1059, 1060, 1061, 1062, 1063, 1064, 1065, 1066, 1067, 1068, 1069, 1070, 1071, 1072, 1073, 1074, 1075, 1076, 1077, 1078, 1079, 1080, 1081, 1082, 1083, 1084, 1085, 1086, 1087, 1088, 1089, 1090, 1091, 1092, 1093, 1094, 1095, 1096, 1097, 1098, 1099, 1110, 1111, 1112, 1113, 1114, 1115, 1116, 1117, 1118, 1119, 1121, 1124, 1125, 1126, 1131, 1132, 1133, 1134, 1137, 1138, 1139, 1139¹, 1154, 1191, 1192, 1193, 1208, 1210, 1228, 1249, 1252, 1253, 1257, 1258, 1262, 1263, 1264, 1265, 1266, 1267, 1268, 1269, 1270, 1271, 1272, 1273, 1274, 1284, 1285, 1323, 1463, 1471, 1507³, 1508, 1510, 1511, 1511¹
- pending: Art. 198 from 2027-01-01
- pending: Art. 274 from 2027-01-01
- pending: Art. 274 from 2027-01-01
- pending: Art. 286 from 2027-01-01
- pending: Art. 657 from 2027-06-01
- pending: Art. 657¹ from 2027-06-01
- pending: Art. 657² from 2027-06-01
- pending: Art. 657³ from 2027-06-01
- pending: Art. 658 from 2027-06-01
- pending: Art. 659 from 2027-06-01
- pending: Art. 660 from 2027-06-01
- pending: Art. 661 from 2027-06-01
- pending: Art. 662 from 2027-06-01
- pending: Art. 662¹ from 2027-06-01
- pending: Art. 662² from 2027-06-01
- pending: Art. 663 from 2027-06-01
- pending: Art. 664 from 2027-06-01
- pending: Art. 665 from 2027-06-01
- pending: Art. 666 from 2027-06-01
- pending: Art. 667 from 2027-06-01

## Doubtful spaces (decided with the PDF)

- dropped at edge: 5525
- kept (space in PDF): 49
- already spaced: 454
- kept (PDF can't tell): 16
- removed (next to punctuation): 98
- removed (no space in PDF): 38

## Notes

Headings found without matsne's heading link (recognized by their text):

- მუხლი 281^1. დაგირავებული სატრანსპორტო საშუალების ან/და სასოფლო-სამეურნეო მანქან
- მუხლი 1509. კერძო და საჯარო სამართლის იურიდიული პირები
