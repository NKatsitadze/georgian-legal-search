
## Stage 1: Pinecone vs current site search (2026-11-30 21:49)

dev (85 questions), cached rewrites
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| site original | 0.558 | 0.694 | 0.798 | 0.563 | 0.729 |
| site both_rw2x | 0.712 | 0.800 | 0.900 | 0.726 | 0.847 |
| pinecone original | 0.555 | 0.694 | 0.794 | 0.560 | 0.729 |
| pinecone both_rw2x | 0.712 | 0.800 | 0.900 | 0.725 | 0.847 |
original: identical top-5 articles on 64/85 questions; pinecone − site nDCG@10 -0.0029, questions changed 9
both_rw2x: identical top-5 articles on 61/85 questions; pinecone − site nDCG@10 -0.0003, questions changed 5

## Stage 3: Haiku rerank, haiku-nothink (2026-11-30 23:20)

dev (85 questions), cached rewrites, Haiku thinking disabled
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| no rerank | 0.712 | 0.800 | 0.900 | 0.725 | 0.847 |
| rerank haiku-nothink | 0.777 | 0.894 | 0.924 | 0.795 | 0.906 |
rerank − no rerank nDCG@10: +0.065 (95% CI +0.030 … +0.103); better on 21, worse on 3
Haiku failures: 39 ['api: 429']; latency p50 7.3 s, p90 9.2 s; tokens per question 37,632 in / 83 out = $0.0038 per question

## Stage 3: Haiku rerank, haiku-nothink (2026-11-30 23:24)

dev (85 questions), cached rewrites, Haiku thinking disabled
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| no rerank | 0.712 | 0.800 | 0.900 | 0.725 | 0.847 |
| rerank haiku-nothink | 0.845 | 0.929 | 0.953 | 0.871 | 0.941 |
rerank − no rerank nDCG@10: +0.133 (95% CI +0.085 … +0.183); better on 34, worse on 5
Haiku failures: 0 []; latency p50 6.0 s, p90 9.8 s; tokens per question 39,974 in / 82 out = $0.0040 per question

## Stage 4: written answer, haiku-nothink (2026-11-30 23:49)

dev: 85 questions with a correct article + 22 not covered; judged 107/107 (claude-sonnet-5-5, effort medium)
| check | result | gate |
|---|---|---|
| answers produced (no error) | 107/107 | all |
| citations outside [1]..[5] (removed) | 0 answers | counted |
| answers without any citation (when answering) | 0 | 0 |
| advice on the person's own case | 0 | 0 |
| answers with an unsupported statement | 44/107 (41%) | ≤ 5% |
| answers with a wrong citation | 15/107 (14%) | reported |
| not covered → says not covered / partly | 22/22 (100%) | ≥ 90% |
| articles don't answer, but the answer claims to | 0 | reported |
| a correct article among the 5 given (covered questions) | 79/85 (93%) | reported |
Answer length median 90 words; answer time p50 2.8 s, p90 3.5 s; answer cost $0.0010 per question

## Stage 4: written answer, haiku-think (2026-12-01 00:02)

writer claude-haiku-5-5, thinking adaptive; dev: 85 questions with a correct article + 22 not covered; judged 65/107 (claude-sonnet-5-5, effort medium)
| check | result | gate |
|---|---|---|
| answers produced (no error) | 107/107 | all |
| citations outside [1]..[5] (removed) | 0 answers | counted |
| answers without any citation (when answering) | 0 | 0 |
| advice on the person's own case | 0 | 0 |
| answers with an unsupported statement | 12/65 (18%) | ≤ 5% |
| answers with a wrong citation | 5/65 (8%) | reported |
| not covered → says not covered / partly | 22/22 (100%) | ≥ 90% |
| articles don't answer, but the answer claims to | 0 | reported |
| a correct article among the 5 given (covered questions) | 79/85 (93%) | reported |
Answer length median 75 words; answer time p50 7.0 s, p90 9.6 s; answer cost $0.0014 per question

## Stage 4: written answer, haiku-think (2026-12-01 00:07)

writer claude-haiku-5-5, thinking adaptive; dev: 85 questions with a correct article + 22 not covered; judged 107/107 (claude-sonnet-5-5, effort medium)
| check | result | gate |
|---|---|---|
| answers produced (no error) | 107/107 | all |
| citations outside [1]..[5] (removed) | 0 answers | counted |
| answers without any citation (when answering) | 0 | 0 |
| advice on the person's own case | 0 | 0 |
| answers with an unsupported statement | 21/107 (20%) | ≤ 5% |
| answers with a wrong citation | 7/107 (7%) | reported |
| not covered → says not covered / partly | 22/22 (100%) | ≥ 90% |
| articles don't answer, but the answer claims to | 0 | reported |
| a correct article among the 5 given (covered questions) | 79/85 (93%) | reported |
Answer length median 75 words; answer time p50 7.0 s, p90 9.6 s; answer cost $0.0014 per question

## Stage 4: written answer, sonnet-nothink (2026-12-01 00:16)

writer claude-sonnet-5-5, thinking between_tools, prompt answer.md; dev: 85 questions with a correct article + 22 not covered; judged 107/107 (claude-sonnet-5-5, effort medium)
| check | result | gate |
|---|---|---|
| answers produced (no error) | 107/107 | all |
| citations outside [1]..[5] (removed) | 0 answers | counted |
| answers without any citation (when answering) | 0 | 0 |
| advice on the person's own case | 0 | 0 |
| answers with an unsupported statement | 15/107 (14%) | ≤ 5% |
| answers with a wrong citation | 6/107 (6%) | reported |
| not covered → says not covered / partly | 22/22 (100%) | ≥ 90% |
| articles don't answer, but the answer claims to | 0 | reported |
| a correct article among the 5 given (covered questions) | 79/85 (93%) | reported |
Answer length median 87 words; answer time p50 4.3 s, p90 5.3 s; answer cost $0.0196 per question

## Stage 4: written answer, haiku-think-v2 (2026-12-01 00:29)

writer claude-haiku-5-5, thinking adaptive, prompt answer_v2.md; dev: 85 questions with a correct article + 22 not covered; judged 107/107 (claude-sonnet-5-5, effort medium)
| check | result | gate |
|---|---|---|
| answers produced (no error) | 107/107 | all |
| citations outside [1]..[5] (removed) | 0 answers | counted |
| answers without any citation (when answering) | 0 | 0 |
| advice on the person's own case | 0 | 0 |
| answers with an unsupported statement | 17/107 (16%) | ≤ 5% |
| answers with a wrong citation | 11/107 (10%) | reported |
| not covered → says not covered / partly | 21/22 (95%) | ≥ 90% |
| articles don't answer, but the answer claims to | 0 | reported |
| a correct article among the 5 given (covered questions) | 79/85 (93%) | reported |
Answer length median 86 words; answer time p50 8.1 s, p90 10.0 s; answer cost $0.0016 per question

## Stage 4: written answer, quotes-haiku on quotes-haiku questions (2026-12-01 00:37)

(restricted to the 30 questions of run quotes-haiku)
writer claude-haiku-5-5, thinking disabled, prompt answer_quotes.md; dev: 22 questions with a correct article + 8 not covered; judged 27/30 (claude-sonnet-5-5, effort medium)
| check | result | gate |
|---|---|---|
| answers produced (no error) | 30/30 | all |
| citations outside [1]..[5] (removed) | 25 answers | counted |
| answers without any citation (when answering) | 0 | 0 |
| advice on the person's own case | 0 | 0 |
| answers with an unsupported statement | 2/27 (7%) | ≤ 5% |
| answers with a wrong citation | 1/27 (4%) | reported |
| not covered → says not covered / partly | 7/8 (88%) | ≥ 90% |
| articles don't answer, but the answer claims to | 0 | reported |
| a correct article among the 5 given (covered questions) | 19/22 (86%) | reported |
Answer length median 69 words; answer time p50 3.6 s, p90 4.8 s; answer cost $0.0010 per question
quotes kept 68, dropped by the code check 13 {'spans lines': 5, 'label with numbers or too long': 1, 'not a whole sentence': 7}; coverage {'answers': 13, 'partly': 11, 'none': 6}

## Stage 4: written answer, haiku-think on quotes-haiku questions (2026-12-01 00:38)

(restricted to the 30 questions of run quotes-haiku)
writer claude-haiku-5-5, thinking adaptive, prompt answer.md; dev: 22 questions with a correct article + 8 not covered; judged 30/30 (claude-sonnet-5-5, effort medium)
| check | result | gate |
|---|---|---|
| answers produced (no error) | 30/30 | all |
| citations outside [1]..[5] (removed) | 0 answers | counted |
| answers without any citation (when answering) | 0 | 0 |
| advice on the person's own case | 0 | 0 |
| answers with an unsupported statement | 7/30 (23%) | ≤ 5% |
| answers with a wrong citation | 3/30 (10%) | reported |
| not covered → says not covered / partly | 8/8 (100%) | ≥ 90% |
| articles don't answer, but the answer claims to | 0 | reported |
| a correct article among the 5 given (covered questions) | 19/22 (86%) | reported |
Answer length median 77 words; answer time p50 7.4 s, p90 9.6 s; answer cost $0.0013 per question

## Stage 4: written answer, haiku-think-v2 on quotes-haiku questions (2026-12-01 00:38)

(restricted to the 30 questions of run quotes-haiku)
writer claude-haiku-5-5, thinking adaptive, prompt answer_v2.md; dev: 22 questions with a correct article + 8 not covered; judged 30/30 (claude-sonnet-5-5, effort medium)
| check | result | gate |
|---|---|---|
| answers produced (no error) | 30/30 | all |
| citations outside [1]..[5] (removed) | 0 answers | counted |
| answers without any citation (when answering) | 0 | 0 |
| advice on the person's own case | 0 | 0 |
| answers with an unsupported statement | 6/30 (20%) | ≤ 5% |
| answers with a wrong citation | 4/30 (13%) | reported |
| not covered → says not covered / partly | 7/8 (88%) | ≥ 90% |
| articles don't answer, but the answer claims to | 0 | reported |
| a correct article among the 5 given (covered questions) | 19/22 (86%) | reported |
Answer length median 92 words; answer time p50 8.3 s, p90 9.6 s; answer cost $0.0015 per question

## Stage 4: written answer, sonnet-nothink on quotes-haiku questions (2026-12-01 00:38)

(restricted to the 30 questions of run quotes-haiku)
writer claude-sonnet-5-5, thinking between_tools, prompt answer.md; dev: 22 questions with a correct article + 8 not covered; judged 30/30 (claude-sonnet-5-5, effort medium)
| check | result | gate |
|---|---|---|
| answers produced (no error) | 30/30 | all |
| citations outside [1]..[5] (removed) | 0 answers | counted |
| answers without any citation (when answering) | 0 | 0 |
| advice on the person's own case | 0 | 0 |
| answers with an unsupported statement | 6/30 (20%) | ≤ 5% |
| answers with a wrong citation | 2/30 (7%) | reported |
| not covered → says not covered / partly | 8/8 (100%) | ≥ 90% |
| articles don't answer, but the answer claims to | 0 | reported |
| a correct article among the 5 given (covered questions) | 19/22 (86%) | reported |
Answer length median 95 words; answer time p50 4.5 s, p90 5.3 s; answer cost $0.0178 per question

## Stage 4: written answer, quotes-haiku-2 (2026-12-01 00:41)

writer claude-haiku-5-5, thinking disabled, prompt answer_quotes.md; dev: 22 questions with a correct article + 8 not covered; judged 30/30 (claude-sonnet-5-5, effort medium)
| check | result | gate |
|---|---|---|
| answers produced (no error) | 30/30 | all |
| citations outside [1]..[5] (removed) | 26 answers | counted |
| answers without any citation (when answering) | 0 | 0 |
| advice on the person's own case | 0 | 0 |
| answers with an unsupported statement | 0/30 (0%) | ≤ 5% |
| answers with a wrong citation | 1/30 (3%) | reported |
| not covered → says not covered / partly | 8/8 (100%) | ≥ 90% |
| articles don't answer, but the answer claims to | 0 | reported |
| a correct article among the 5 given (covered questions) | 19/22 (86%) | reported |
Answer length median 80 words; answer time p50 3.3 s, p90 4.3 s; answer cost $0.0009 per question
quotes kept 77, dropped by the code check 3 {'not a whole sentence': 2, 'label with numbers or too long': 1}; coverage {'answers': 18, 'partly': 8, 'none': 4}

## Stage 4: written answer, quotes-haiku-full (2026-12-01 00:48)

writer claude-haiku-5-5, thinking disabled, prompt answer_quotes.md; dev: 85 questions with a correct article + 22 not covered; judged 83/107 (claude-sonnet-5-5, effort medium)
| check | result | gate |
|---|---|---|
| answers produced (no error) | 107/107 | all |
| citations outside [1]..[5] (removed) | 95 answers | counted |
| answers without any citation (when answering) | 0 | 0 |
| advice on the person's own case | 0 | 0 |
| answers with an unsupported statement | 0/83 (0%) | ≤ 5% |
| answers with a wrong citation | 6/83 (7%) | reported |
| not covered → says not covered / partly | 22/22 (100%) | ≥ 90% |
| articles don't answer, but the answer claims to | 0 | reported |
| a correct article among the 5 given (covered questions) | 79/85 (93%) | reported |
Answer length median 68 words; answer time p50 3.0 s, p90 4.4 s; answer cost $0.0010 per question
quotes kept 255, dropped by the code check 15 {'label with numbers or too long': 6, 'not a whole sentence': 6, 'not in the article': 3}; coverage {'answers': 70, 'partly': 25, 'none': 12}

## Stage 4 decision (2026-12-01)

Retold answers (the model explains the articles in its own words) kept a statement the given articles do not
support in 41% (Haiku, thinking off), 20% (Haiku, thinking on), 16% (stricter prompt) and 14% (Sonnet 5.5 writer)
of the 107 dev answers: reversed conditions ("unless" → "if"), changed numbers ("2,000" → "up to 2,000"), the
wrong party, and "not covered" for things an article did cover. Differences between these variants were within
noise. The site uses **quote answers** instead (`web/api/_answer.js` `answerQuotes`, `prompts/answer_quotes.md`):
the model picks whole sentences, code checks each one word for word against the article (typography normalized,
line breaks inside a sentence allowed, must start and end at a sentence or paragraph boundary), labels may not
contain numbers, and "not covered" / "partly" use fixed wording. Result: 0 unsupported statements in 83 judged
answers (the full run was stopped at 83 of 107 to save cost), 22/22 "not covered" questions handled, a correct
article quoted whenever one was given (pilot 20/20), $0.001 and ~3 s per answer. The 20-answer review by Nika
was skipped at his request. Spending on stage 4 experiments: about $22, most of it on Sonnet judge runs and the
Sonnet writer, which measured noise or could never be shipped (see the cost rule in CLAUDE.md).

## Pinecone search (2026-12-02 00:21): before batch 1 (7 laws in the index)

dev (85 questions), cached rewrites
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.555 | 0.694 | 0.794 | 0.560 | 0.729 |
| pinecone both_rw2x | 0.703 | 0.800 | 0.900 | 0.718 | 0.847 |

## Pinecone search (2026-12-02 00:23): after batch 1 (13 laws in the index; questions labeled on the first 7)

dev (85 questions), cached rewrites
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.550 | 0.706 | 0.782 | 0.551 | 0.741 |
| pinecone both_rw2x | 0.703 | 0.800 | 0.900 | 0.716 | 0.847 |

## Pinecone search (2026-12-02 00:51), before the Criminal Code (5,186 - 599 records)

dev (85 questions), cached rewrites
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.550 | 0.706 | 0.782 | 0.551 | 0.741 |
| pinecone both_rw2x | 0.703 | 0.800 | 0.900 | 0.716 | 0.847 |

## Pinecone search (2026-12-02 00:53), after the Criminal Code (5,186 records)

nDCG@10 0.703 -> 0.693, hit@5 0.800 -> 0.812, recall@20 unchanged. Dropping the Criminal Code's results from the
rankings explains only -0.001 (2 questions, each with one Criminal Code article pushing the gold down one place); the
rest is a reshuffle among the existing laws (in both directions). Accepted as a small drop.

dev (85 questions), cached rewrites
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.540 | 0.694 | 0.782 | 0.541 | 0.729 |
| pinecone both_rw2x | 0.693 | 0.812 | 0.900 | 0.707 | 0.859 |

## Pinecone search (2026-12-02 01:24), before the Criminal Procedure Code (5,186 records)

dev (85 questions), cached rewrites
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.540 | 0.694 | 0.782 | 0.541 | 0.729 |
| pinecone both_rw2x | 0.693 | 0.812 | 0.900 | 0.707 | 0.859 |

## Pinecone search (2026-12-02 01:26), after the Criminal Procedure Code (5,693 records)

nDCG@10 0.693 -> 0.692, hit@5 and recall@20 unchanged; no dev question has a Criminal Procedure article above its gold.

dev (85 questions), cached rewrites
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.547 | 0.718 | 0.771 | 0.551 | 0.753 |
| pinecone both_rw2x | 0.692 | 0.812 | 0.900 | 0.706 | 0.859 |

## Pinecone search (2026-12-04 17:58), before the Civil Procedure Code (5,693 records)

dev (85 questions), cached rewrites
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.547 | 0.718 | 0.771 | 0.551 | 0.753 |
| pinecone both_rw2x | 0.692 | 0.812 | 0.900 | 0.706 | 0.859 |

## Pinecone search (2026-12-04 18:00), after the Civil Procedure Code and the parser 0.1.5 fixes (6,395 records)

nDCG@10 0.692 -> 0.698, hit@5 0.812 -> 0.824, recall@20 unchanged; no dev question has a Civil Procedure article above its
gold (the gain comes from the re-chunked Criminal Code/Criminal Procedure and the fixed texts)

dev (85 questions), cached rewrites
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.540 | 0.706 | 0.782 | 0.540 | 0.741 |
| pinecone both_rw2x | 0.698 | 0.824 | 0.900 | 0.711 | 0.871 |

## Pinecone search (2026-12-04 18:25), before the General Administrative Code (6,395 records)

dev (85 questions), cached rewrites
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.540 | 0.706 | 0.782 | 0.540 | 0.741 |
| pinecone both_rw2x | 0.698 | 0.824 | 0.900 | 0.711 | 0.871 |

## Pinecone search (2026-12-04 18:27), after the General Administrative Code (6,587 records)

nDCG@10 0.698 -> 0.700, hit@5 0.824 -> 0.835, recall@20 0.900 -> 0.894; no dev question has a General Administrative
Code article above its gold.

dev (85 questions), cached rewrites
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.537 | 0.706 | 0.782 | 0.536 | 0.741 |
| pinecone both_rw2x | 0.700 | 0.835 | 0.894 | 0.713 | 0.882 |

## Pinecone search (2026-12-04 18:59), new-law questions (testset/new-laws.jsonl, 30 approved by Nika), original question only

newlaws (30 questions), no rewrites (original question only)
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.563 | 0.667 | 0.867 | 0.563 | 0.667 |

Per question (original question only): the gold is in the top 5 for 20/30 and in the top 20 for 26/30. Misses are
everyday wording the law doesn't use: "ქურდი შემოიჭრა … ჩავარტყი" (self-defence, Criminal Code 28: the search finds
theft, 177), "13 წლის ბიჭმა … მოიპარა" (age of criminal responsibility, 33), the appeal deadline from a "district
court" (Civil Procedure 369), expropriation of land (Constitution 19). The site's AI rewrite exists for exactly this.

## Pinecone search (2026-12-04 19:21)

dev (85 questions), cached rewrites haiku-nothink
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.537 | 0.706 | 0.782 | 0.536 | 0.741 |
| pinecone both_rw2x | 0.700 | 0.835 | 0.894 | 0.713 | 0.882 |

## Pinecone search (2026-12-04 19:22)

dev (85 questions), cached rewrites haiku-v2
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.537 | 0.706 | 0.782 | 0.536 | 0.741 |
| pinecone both_rw2x | 0.693 | 0.847 | 0.900 | 0.712 | 0.871 |

## Pinecone search (2026-12-04 19:22)

newlaws (30 questions), cached rewrites haiku-nothink
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.563 | 0.667 | 0.867 | 0.563 | 0.667 |
| pinecone both_rw2x | 0.695 | 0.867 | 0.933 | 0.695 | 0.867 |

## Pinecone search (2026-12-04 19:22)

newlaws (30 questions), cached rewrites haiku-v2
| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |
|---|---|---|---|---|---|
| pinecone original | 0.563 | 0.667 | 0.867 | 0.563 | 0.667 |
| pinecone both_rw2x | 0.749 | 0.900 | 0.967 | 0.749 | 0.900 |
