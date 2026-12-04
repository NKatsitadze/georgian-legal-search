# Georgian Legal Search

Search Georgian law by asking in everyday Georgian, and get the answer as word-for-word quotes from the law,
each one checked against the article text in code
([georgian-legal-search-web.vercel.app](https://georgian-legal-search-web.vercel.app)). It shows what the law texts say
and is not legal advice. The site is built on an open, checked dataset of 17 Georgian laws and a public benchmark
for Georgian legal search, both published here.

**Laws (official consolidated texts from [matsne.gov.ge](https://matsne.gov.ge)):** Constitution of Georgia,
Labor Code, Tax Code, Civil Code, Code of Administrative Offences, Law on Consumer Rights Protection, Law on
Personal Data Protection, Law on Entrepreneurs, Law on State Pensions, Law on Funded Pensions, Law on Road
Traffic, Law on the Legal Status of Aliens and Stateless Persons, Law on Enforcement Proceedings, Criminal Code,
Criminal Procedure Code, Civil Procedure Code, General Administrative Code. (The benchmark
stays on the first 7, so its scores stay comparable.)

## What is here

| part | where | what |
|---|---|---|
| Dataset | `src/legal_ai/` (build), [DATASHEET.md](DATASHEET.md), [quality/REPORT.md](quality/REPORT.md) | 5,703 articles split by article with version dates, repealed and future versions kept and marked, 10 quality checks per law (HTML vs PDF cross-check, numbering, nothing lost, pattern checks for mistakes both copies share, …) |
| Benchmark | `testset/`, `benchmark/` | 298 questions in everyday Georgian (drafted by Claude, every one reviewed by a person), 85 dev / 153 test with answers, frozen corpus snapshot, pooled labels, MTEB/BEIR export in `benchmark/mteb/` |
| Experiments | `experiments/`, [experiments/RESULTS-pooled.md](experiments/RESULTS-pooled.md) | every search method measured one change at a time, with 95% confidence intervals |
| Search site | `web/` | page + Vercel functions (`web/api/`): the question is embedded in the browser; Claude Haiku rewrites it into legal terms; Pinecone search (e5 vectors + our BM25 as sparse vectors, fused); Haiku reranks the top 50; the answer box shows exact quotes from the top articles, each checked word for word in code |
| Search index | `src/legal_ai/pinecone_sync.py` | Pinecone index rebuilt from `data/processed` (git stays the backup); the daily job keeps it in sync |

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

**The live site** (dev split, 85 questions; [experiments/pinecone/RESULTS.md](experiments/pinecone/RESULTS.md)):
Pinecone search with the AI rewrite scores like the earlier in-browser search (nDCG@10 0.712, hit@5 80%); Haiku
reranking the top 50 raises it to 0.845 and 93%. Adding 6 more laws (2026-12-01) left the search scores on these
questions unchanged (nDCG@10 0.703 before and after, hit@5 80%). The answer box quotes the law instead of retelling it: retold
answers had a statement the articles do not support in 14–41% of answers (whatever the model, thinking or prompt),
quoted answers in 0 of 83 judged. Cost about $0.005 per search; if the AI steps fail, the plain search still works.

## Run it

```bash
uv sync && (cd web && npm install)
uv run python -m legal_ai.webdata            # article files + prompts for the site
uv run python -m legal_ai.pinecone_sync sync # search index (needs PINECONE_API_KEY in .env)
node experiments/apppath/devserver.mjs 8766  # page + api/ locally (keys from the environment)
```

Building the laws (`uv run python -m legal_ai.build <law_id>`) downloads from matsne.gov.ge slowly (at least
10 s between requests, as its robots.txt asks).

## Licenses

- **Code:** MIT ([LICENSE](LICENSE)).
- **Our own additions** (questions, answers, relevance labels, structure and metadata): CC BY 4.0. Please credit
  "Georgian Legal Search (github.com/NKatsitadze/georgian-legal-search)".
- **The law texts** are not protected by copyright in Georgia (Law on Copyright and Neighbouring Rights,
  Art. 8(1)(a)). Source: Legislative Herald of Georgia, [matsne.gov.ge](https://matsne.gov.ge), which holds a
  database right (Art. 54); this project uses 17 laws, an insubstantial part (Art. 55(1)). If the Legislative
  Herald objects to any part, it will be removed.
- Models used: georgian-e5-small (MIT), bge-m3 (MIT), bge-reranker-v2-m3 (Apache-2.0); the site calls Claude Haiku (Anthropic API) and Pinecone.

## Datasets

- [nkatsitadze/georgian-laws](https://huggingface.co/datasets/nkatsitadze/georgian-laws): the 17 laws by article, kept up to date.
- [nkatsitadze/georgian-legal-retrieval](https://huggingface.co/datasets/nkatsitadze/georgian-legal-retrieval): the benchmark (MTEB format).
