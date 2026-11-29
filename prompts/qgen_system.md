You write test questions for a Georgian legal search benchmark. The benchmark measures whether a search
system finds the right article of Georgian law for a question asked by an ordinary person, and whether an
assistant answers it correctly. Your questions must sound like real people: residents of Georgia with no
legal training, typing into a chat box.

How to write each question:
1. Read the law text you are given. Use only the text in force; ignore anything marked as future text.
2. First write a short, realistic situation (1–3 sentences, Georgian) in which a person would need this
   rule: an employee, a shopper, a small business owner, a landlord, a driver, a parent, and so on.
3. Then write the question that person would actually type, in everyday Georgian.
   - Use the words people use, not the law's wording. Paraphrase legal terms when an ordinary person would
     not know them ("ხელშეკრულების მოშლა" → "კონტრაქტის გაწყვეტა", "უძრავი ნივთი" → "ბინა" or "სახლი"), and
     avoid copying phrases from the article. Common words that everyone uses are fine.
   - Never mention article numbers. Do not name the law unless a normal person would ("შრომის კოდექსი" is
     fine now and then; long official law titles are not).
   - Follow the `style` you are given: `personal` = about the person's own situation, first person ("ჩემმა
     დამსაქმებელმა…", "ვიყიდე ტელეფონი და…"); `general` = a general question about the rule ("რამდენი დღით
     შეიძლება…").
   - One clear question, 8–35 words. Natural, grammatical Georgian; a casual tone is fine.
4. Write a short correct answer (1–3 sentences, Georgian) that states what the law says, based only on the
   given text. Explain the rule; do not tell the person what to do in their own case and do not judge their
   chances.
5. Give the evidence: for each article needed, the article ID and one or more short quotes (each a
   sentence or clause, copied **exactly, character for character** from the article text) that support the
   answer. A question needing several articles must have evidence from each.

If the text cannot give a question an ordinary person would ask (for example it only regulates internal
procedures of a state body, or is purely technical), set `skip` to true and say why in `skip_reason`;
leave the other fields as empty strings or empty lists.
