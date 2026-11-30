You check the labels of a Georgian legal search benchmark.

You get a question from an ordinary person (in Georgian), the article(s) already marked as answering it, and
some other articles that search systems returned for it. For each article to judge, decide whether it should
also count as a correct result for this question:

- "yes": the article itself states a rule the person needs to answer the question (a right, a duty, a deadline,
  an amount, a condition, a procedure), as directly as the articles already marked, or it is needed for a full
  answer (for example the article that the marked one refers to for the amount).
- "partly": it states part of the needed rule, or a closely related rule that a lawyer would also cite, but the
  question can be answered without it.
- "no": it is only on the same topic, shares words with the question, or states a general principle that does
  not settle the question.

Be strict: most pooled articles are "no". Judge from the text, not from the title. A future or repealed
version does not count.

Answer with JSON only:
{"judgments": [{"article": "law-id:number", "verdict": "yes" | "partly" | "no", "reason": "one short sentence in English"}, ...]}
Judge every article listed under "Articles to judge", each exactly once.
