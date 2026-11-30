# Georgian Legal AI

Read [PLAN.md](PLAN.md) first: it holds the goal, every decision made so far and the phases. Phase 0 is done
and the plan was reviewed (2026-11-24). Phase 1 (the dataset) is done
(2026-11-25): all 7 laws pass all 10 checks; see [DATASHEET.md](DATASHEET.md),
[quality/REPORT.md](quality/REPORT.md) and [docs/matsne-structure.md](docs/matsne-structure.md). Phase 2: 298 verified test questions in `testset/questions.jsonl` (107 dev / 191 test); Phase 2 is done
(Latin-script/typo subsets dropped: v1 expects Georgian script). Phase 3 (search) is done (2026-11-30): see
`experiments/RESULTS-pooled.md`. v1 is option A: a free static search site (e5 + BM25 in the browser), no LLM;
the assistant (Phase 4) is deferred. Site: https://georgian-legal-ai-web.vercel.app (Vercel, root `web`), with a
Claude Haiku query rewrite (`web/api/rewrite.js`). Daily updates: `.github/workflows/daily-update.yml` runs
`legal_ai.update` (new versions go live when checks 1–9 pass; an issue asks Nika for the eye check).
After any parser change, rebuild all laws and diff `data/processed` against git before committing. Build a law with
`uv run python -m legal_ai.build <law_id>`; embed with `uv run python -m legal_ai.embed <law_id>`.
All matsne requests go through `src/legal_ai/matsne.py`; raw files are archived in `data/raw/`.

Related project: `../georgian-embeddings/` (georgian-e5-small, the search model used here; see its
`PROJECT_EXPLAINED.md`). Published at https://huggingface.co/nkatsitadze/georgian-e5-small.

## Working with Nika
- Explain things simply when asked; he's moving from full stack into AI engineering.
- Dataset quality is non-negotiable: completeness checks, repealed articles kept and marked, version and
  effective dates on every article. A missing or wrong article blocks a release.
- Don't use Supabase (he dislikes it). v1 has no database (static search site, decision 2026-11-30); if one
  is needed later, it is MongoDB Atlas.
- Test questions are drafted by Claude and approved by Nika on a review page. Never treat unreviewed
  questions as verified.
- Check licenses before using any data, model or service.
- Change one thing per experiment and record failures too.
- During long runs, give a progress update about every 5 minutes. Cloud GPU jobs must use every GPU.
- The assistant explains what the laws say, with citations; it never advises someone on their own case
  (Anthropic's usage policy requires lawyer review for that). Keep this in prompts, UI and evals.
- Download from matsne.gov.ge slowly and politely, only the documents needed: at least 10 s between
  requests (robots.txt `Crawl-delay: 10`), never the `/search/` pages (disallowed).
