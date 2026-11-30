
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
