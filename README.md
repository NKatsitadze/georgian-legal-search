# Georgian Legal AI

An open, checked dataset of 7 Georgian laws, a public benchmark for Georgian legal search, and a free search
site built on them. The site finds the articles that relate to a question asked in everyday Georgian; it shows
what the law texts say and is not legal advice.

**Laws (official consolidated texts from [matsne.gov.ge](https://matsne.gov.ge)):** Labor Code, Tax Code,
Civil Code, Code of Administrative Offences, Law on Consumer Rights Protection, Law on Personal Data
Protection, Law on Entrepreneurs.

## What is here

| part | where | what |
|---|---|---|
| Dataset | `src/legal_ai/` (build), [DATASHEET.md](DATASHEET.md), [quality/REPORT.md](quality/REPORT.md) | 3,294 articles split by article with version dates, repealed and future versions kept and marked, 10 quality checks per law (HTML vs PDF cross-check, numbering, nothing lost, …) |
| Benchmark | `testset/`, `benchmark/` | 298 questions in everyday Georgian (drafted by Claude, every one reviewed by a person), 85 dev / 153 test with answers, frozen corpus snapshot, pooled labels, MTEB/BEIR export in `benchmark/mteb/` |
| Experiments | `experiments/`, [experiments/RESULTS-pooled.md](experiments/RESULTS-pooled.md) | every search method measured one change at a time, with 95% confidence intervals |
| Search site | `web/` | static site; search runs in the visitor's browser, nothing is sent anywhere |

## Results (test split, 153 questions, nDCG@10 / right article in top 5)

| method | nDCG@10 | hit@5 |
|---|---|---|
| BM25 (first 6 letters of each word) | 0.36 | 0.49 |
| [georgian-e5-small](https://huggingface.co/nkatsitadze/georgian-e5-small) | 0.46 | 0.61 |
| e5 + BM25 (the free site) | 0.51 | 0.63 |
| bge-m3 | 0.64 | 0.80 |
| bge-reranker-v2-m3 on bge-m3 + BM25 | 0.72 | 0.84 |
| Claude Haiku reranking the top 50 of e5 + BM25 | **0.82** | **0.88** |

Scores include 43 extra correct articles found by pooling and confirmed by a person. Details, failures and
the dev-split numbers are in [PLAN.md](PLAN.md) (Phase 3).

## Run it

```bash
uv sync
uv run python -m legal_ai.webdata        # site data from the processed laws (data/ is not in git)
cd web && python3 -m http.server 8765    # then open http://localhost:8765
```

Building the laws (`uv run python -m legal_ai.build <law_id>`) downloads from matsne.gov.ge slowly (at least
10 s between requests, as its robots.txt asks).

## Licenses

The law texts are not protected by copyright in Georgia (Law on Copyright and Neighbouring Rights, Art. 8(1)(a)).
The license for this project's own code and additions (questions, labels, metadata) is still to be decided.
The search model georgian-e5-small is MIT; bge-m3 is MIT and bge-reranker-v2-m3 is Apache-2.0.
