
## haiku on dev (2026-11-30 17:31), API {'in': 57073, 'out': 14744, 'usd': 0.01308, 'seconds_p50': 1.6800477504730225, 'seconds_p90': 1.9365910053253175}

rewrite model claude-haiku-5-5, dev (85 questions)
| variant | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| original | 0.558 | 0.694 | 0.798 | 0.563 | 0.729 |
| rewrite | 0.357 | 0.412 | 0.494 | 0.354 | 0.424 |
| both | 0.653 | 0.835 | 0.873 | 0.661 | 0.894 |
rewrite − original nDCG@10: -0.201 (95% CI -0.317 … -0.084)
both − original nDCG@10: +0.095 (95% CI +0.037 … +0.150)

## haiku-nothink on dev (2026-11-30 17:34), API {'in': 56988, 'out': 13154, 'usd': 0.01228, 'seconds_p50': 1.6668100357055664, 'seconds_p90': 2.0023749828338624}

rewrite model claude-haiku-5-5, dev (85 questions)
| variant | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| original | 0.558 | 0.694 | 0.798 | 0.563 | 0.729 |
| rewrite | 0.614 | 0.776 | 0.894 | 0.630 | 0.812 |
| both | 0.693 | 0.812 | 0.920 | 0.710 | 0.871 |
rewrite − original nDCG@10: +0.056 (95% CI -0.037 … +0.143)
both − original nDCG@10: +0.135 (95% CI +0.073 … +0.193)

## haiku-nothink on dev (2026-11-30 17:34), API {'in': 0, 'out': 0}

rewrite model claude-haiku-5-5, dev (85 questions)
| variant | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| original | 0.558 | 0.694 | 0.798 | 0.563 | 0.729 |
| rewrite | 0.614 | 0.776 | 0.894 | 0.630 | 0.812 |
| both | 0.693 | 0.812 | 0.920 | 0.710 | 0.871 |
| both_rw2x | 0.713 | 0.812 | 0.900 | 0.726 | 0.859 |
rewrite − original nDCG@10: +0.056 (95% CI -0.037 … +0.143)
both − original nDCG@10: +0.135 (95% CI +0.073 … +0.193)
both_rw2x − original nDCG@10: +0.155 (95% CI +0.089 … +0.228)

## haiku-nothink on test (2026-11-30 17:40), API {'in': 102427, 'out': 23283, 'usd': 0.02188, 'seconds_p50': 1.6111397743225098, 'seconds_p90': 1.9760306835174561}

rewrite model claude-haiku-5-5, test (153 questions)
| variant | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| original | 0.504 | 0.608 | 0.736 | 0.510 | 0.641 |
| rewrite | 0.643 | 0.771 | 0.889 | 0.652 | 0.778 |
| both | 0.680 | 0.837 | 0.932 | 0.689 | 0.856 |
| both_rw2x | 0.701 | 0.850 | 0.912 | 0.709 | 0.856 |
rewrite − original nDCG@10: +0.138 (95% CI +0.066 … +0.210)
both − original nDCG@10: +0.175 (95% CI +0.128 … +0.222)
both_rw2x − original nDCG@10: +0.196 (95% CI +0.145 … +0.247)

## Prompt v2: "name the legal question first, and general rules (age, defence, time limits)" (2026-12-04)

Cost $0.024 (Haiku: old prompt on newlaws $0.0043; v2 on dev $0.0152 and newlaws $0.0049). Search: Pinecone,
both_rw2x (the site's method), before the rerank step.

| set | prompt | nDCG@10 | hit@5 | recall@20 |
|---|---|---|---|---|
| dev (85, original 7 laws) | live (haiku-nothink) | 0.700 | 0.835 | 0.894 |
| dev | v2 | 0.693 | 0.847 | 0.900 |
| newlaws (30) | live | 0.695 | 0.867 | 0.933 |
| newlaws | v2 | 0.749 | 0.900 | 0.967 |

Per question the churn is large: dev 20 better / 20 worse, newlaws 8 better / 7 worse, so the dev change is noise
and the newlaws gain (n=30) is suggestive, not proven. The motivating question ("13 წლის ბიჭმა ტელეფონი
მოიპარა", Criminal Code 33) is not in the top 20 with either prompt, although v2's rewrite leads with "სისხლის
სამართლებრივი პასუხისმგებლობის მინიმალური ასაკი": Art. 33 says "შეურაცხაობა ასაკის გამო … არ შეერაცხება ბრალად
… თოთხმეტი წელი", sharing almost no words with that. On the live site the reranker (top 50) lifts it to 5th.
A vocabulary gap like this needs the law side changed (e.g. example questions per article), not the rewrite.
