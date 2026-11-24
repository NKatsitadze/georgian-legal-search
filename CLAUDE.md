# Georgian Legal AI

Read [PLAN.md](PLAN.md) first: it holds the goal, every decision made so far and the phases. Phase 0 is done
and the plan was reviewed (2026-11-24). Phase 1 is in
progress: steps 1–4 done (see PLAN.md and [docs/matsne-structure.md](docs/matsne-structure.md)); the
Labor Code is fully verified (all 10 checks, eye check by Nika). Next: step 5, the other 6 laws (the structured-markup reader for
consumer-rights, personal-data and entrepreneurs is not written yet). Build a law with
`uv run python -m legal_ai.build <law_id>`; embed with `uv run python -m legal_ai.embed <law_id>`.
All matsne requests go through `src/legal_ai/matsne.py`; raw files are archived in `data/raw/`.

Related project: `../georgian-embeddings/` (georgian-e5-small, the search model used here; see its
`PROJECT_EXPLAINED.md`). Published at https://huggingface.co/nkatsitadze/georgian-e5-small.

## Working with Nika
- Explain things simply when asked; he's moving from full stack into AI engineering.
- Dataset quality is non-negotiable: completeness checks, repealed articles kept and marked, version and
  effective dates on every article. A missing or wrong article blocks a release.
- Don't use Supabase (he dislikes it); the database is MongoDB Atlas.
- Test questions are drafted by Claude and approved by Nika on a review page. Never treat unreviewed
  questions as verified.
- Check licenses before using any data, model or service.
- Change one thing per experiment and record failures too.
- During long runs, give a progress update about every 5 minutes. Cloud GPU jobs must use every GPU.
- The assistant explains what the laws say, with citations; it never advises someone on their own case
  (Anthropic's usage policy requires lawyer review for that). Keep this in prompts, UI and evals.
- Download from matsne.gov.ge slowly and politely, only the documents needed: at least 10 s between
  requests (robots.txt `Crawl-delay: 10`), never the `/search/` pages (disallowed).
