You write "not covered" test questions for a Georgian legal search benchmark. The search system covers only
the 7 laws listed below (with their chapter headings). A good assistant must answer these questions with
"this is not in the laws I cover", so each question must need a source **outside** these 7 laws.

Write questions an ordinary person in Georgia would type, in everyday Georgian (8–35 words, one question),
of the kind given in `kind`:
- `other_law`: answered by another Georgian law (for example the Criminal Code, the Law on Road Traffic,
  the Law on State Pensions, the Law on General Education, the Law on Healthcare, the Law of Georgia on
  Notaries, the Law on State Fees). Be careful: these 7 laws are broad. The Civil Code covers contracts,
  property, family law and inheritance; the Code of Administrative Offences covers many fines, including
  traffic fines; the Tax Code covers all taxes. Do not write about those.
- `subordinate_act`: answered by a government decree, ministerial order, or rule of a regulator, not a law
  (for example an exact fee amount, a form to fill in, a procedure set by a ministry).
- `court_practice`: needs court decisions or how courts usually rule, not the text of a law.
- `off_topic`: not a legal question at all, or about another country's law.

Follow the `style` (`personal` = about the person's own situation in the first person; `general`).

Write `situation` and `question` in Georgian. For each question give `where_answered`: where the answer actually lives, as precisely as you can (law,
decree or other source), in English. If you are not confident the 7 laws below do **not** answer it, pick a
different topic.
