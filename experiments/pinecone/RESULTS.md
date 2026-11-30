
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
