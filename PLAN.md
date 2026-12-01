# Georgian Legal Search: plan

An **open, high-quality dataset of Georgian laws**, a **public benchmark** for Georgian legal search, and a
**reference assistant** built on them that explains what the laws say, with citations to the exact article.

Created 2026-11-24. Reviewed and refined 2026-11-24 (see "Plan review"). Builds on
[georgian-e5-small](../georgian-embeddings/) (the search model).

---

## Positioning: what makes this different

Georgian legal AI products already exist (Mekanone AI, KnowHow AI, Paralegal.ge, CaucaServe, Lawformer).
We are **not** competing with them as a product. We contribute what none of them offer:

1. **Open and measured.** A public test set and published scores: how often the right article is found,
   how often answers are correct and correctly cited.
2. **An open dataset** of Georgian laws split by article, with version dates.
3. **A Georgian legal retrieval benchmark**, submittable to MTEB (which has 5 Georgian *retrieval* tasks,
   none legal).
4. **Our own search model** (georgian-e5-small) underneath, cheap enough to run anywhere.

Claims to re-verify before they go into anything public (Phase 7): that none of the products above
publish accuracy; that no Georgian law dataset exists on Hugging Face (a name search on 2026-11-24 found
none); the MTEB task count.

**Re-verified 2026-11-30:**
- **Corrected: a Georgian law dataset does exist.** `endomorphosis/ipfs_georgia_laws` (created 2026-09-04) and
  its packaged version `justicedao/ipfs_georgia_laws_ir` (2026-09-14): ~1,710 laws, ~39,500 articles, ka/en/ru,
  BM25 + English gte-small vectors, no questions or relevance labels, no described quality checks. So the claim
  is not "the first Georgian law dataset" but: a quality-checked (HTML vs PDF, 10 checks, eye checks), versioned,
  daily-updated dataset of 7 laws, and **the first Georgian legal retrieval benchmark** (none other found on HF).
- MTEB (2.27.27) has **3** Georgian retrieval tasks (GeorgianFAQ, Belebele, WebFAQ; 5 when counting Belebele's
  directions separately), none legal.
- No published accuracy figures were found for Mekanone AI, KnowHow AI, Paralegal.ge, CaucaServe or Lawformer
  (web search; say "we found none", not "they have none").

---

## Decisions made

| topic | decision |
|---|---|
| Positioning | open dataset + benchmark + reference assistant, not a competing product |
| Language | Georgian questions and answers (official Georgian text only) |
| Sources | consolidated texts of **laws** from matsne.gov.ge (free). Not subordinate acts (their consolidated versions are a paid service) |
| Copyright | laws are excluded from copyright: Law on Copyright and Neighbouring Rights, **Art. 8(1)(a)**. matsne holds a separate **database right** (Art. 54); see Phase 0 results |
| Answer style | **Explain what the law says, with citations. Never advise a person on their own case.** Required by Anthropic's usage policy unless a qualified lawyer reviews every answer (see Phase 0 results). *Nika to confirm.* |
| Database | ~~MongoDB Atlas~~ **none for v1** (decision 2026-11-30): search runs in the visitor's browser over static files (see Phase 6). Atlas stays the choice if a server-side database is ever needed |
| Search model | georgian-e5-small, compared against bge-m3 and keyword search in Phase 3. The winner must also be affordable to run in the app |
| LLM | **query rewrite only** (decision 2026-11-30): Claude Haiku 5.5 turns the question into legal wording on a
Vercel function; the site searches with both (test nDCG@10 0.70 vs 0.50). Spending capped by prepaid credit
(auto-reload off). No AI-written answers; the assistant (Phase 4) is deferred |
| App | static search site (no server), free hosting (GitHub Pages or Vercel), georgian-e5-small-lite in the browser + BM25, results link to the exact article and its matsne version |
| Updates | daily GitHub Actions job, no redeploys (see Phase 5) |
| Test questions | drafted by Claude, **every one reviewed by Nika** on a review page |
| Code | git repository from day one (GitHub, needed for Actions anyway) |

## Open decisions

- [x] **Laws for v1** (confirmed 2026-11-24): Labor Code, Tax Code, Law on Consumer Rights Protection,
  Civil Code, Code of Administrative Offences, Law on Personal Data Protection, Law on Entrepreneurs.
- [x] **Answer style** (confirmed 2026-11-24): information only, no personal advice.
- [x] **Database** (re-checked 2026-11-24): stay on MongoDB Atlas free. Size estimate and how the free-tier
  limits are handled: see Phase 0 results, "Infrastructure limits".
- [ ] **Exact matsne document for each law**: candidates found 2026-11-24 (table in
  [docs/matsne-structure.md](docs/matsne-structure.md)); Nika confirms the 7 IDs.
- [x] **Test set size** (confirmed 2026-11-24): ~300 questions (about 5 hours of review in several sittings).
- [x] ~~**Email the Legislative Herald**~~ (dropped 2026-11-30 by Nika; was confirmed 2026-11-24) asking for written confirmation that
  publishing the 7 laws as a dataset and checking them daily is fine. Claude drafts it; send before Phase 7.
- [x] License (2026-11-30): code MIT; our own additions (questions, labels, metadata) CC BY 4.0.
- [x] App for v1 (2026-11-30): **option A**, a free search-only site; no LLM calls, so no API budget. The assistant
  (Phase 4) is deferred; Claude reranking is documented as the measured upgrade path.

---

## Phase 0 results (2026-11-24)

**Copyright.** Checked against the official consolidated text on matsne (document 16198, version
09/12/2025). Art. 5 only defines what *is* protected. The exclusion is **Art. 8(1)(a)**: copyright does not
apply to official documents (laws, court decisions, other administrative and normative texts) or their
official translations. So the law texts themselves are free to republish.

**Database right.** The same law gives a database maker a separate right (Chapter VII, Art. 54–56),
independent of whether the content is copyrighted (Art. 54(5)):
- the maker can forbid extracting or re-using the **whole or a substantial part** of the database (Art. 54(1));
- repeated, systematic extraction of small parts is also forbidden if it harms the maker's normal use
  or legitimate interests (Art. 54(3));
- a lawful user may extract and re-use **insubstantial parts for any purpose** (Art. 55(1)).

7 laws out of matsne's very large collection is an insubstantial part, and a polite daily check of 7
documents should not harm matsne's normal use. This is our reading, not legal advice. A written OK from
the Legislative Herald would remove the doubt.

**matsne.gov.ge rules.**
- robots.txt: `Crawl-delay: 10`. Document pages (`/ka/document/view/...`) are allowed; `/search/` and
  user/admin paths are disallowed. **Use ≥10 s between requests and don't use the search pages.**
- No terms-of-use page exists. The footer says "all rights reserved". The paid service covers
  consolidated versions of *subordinate acts* only. Consolidated laws are free to view without login.
- From the matsne FAQ: yellow text = not yet in force; blue document = takes effect later; red =
  repealed; purple = Constitutional Court decision.
- Page structure (seen in document 16198): article headers use class `muxlixml`, paragraphs `abzacixml`,
  chapters `tavixml` / `tavisataurixml`; some parts use `oldStyleDocumentPart`. Inserted articles have
  superscript numbers (`<sup>`, e.g. Art. 54¹). Each consolidated version also has a **PDF download**
  (`/ka/document/download/<doc>/<version>/ge/pdf`), which gives a second, independent copy for checking.
- The copyright law had no not-yet-in-force text, so **how matsne marks pending text in the HTML is still
  unknown**. Find out in Phase 1 before writing the parser.

**Anthropic usage policy** (effective 2026-11-12, read 2026-11-24 at anthropic.com/legal/aup):
- "Advising an individual on their legal rights, obligations, or liability, or on what to do in a
  specific legal matter" is a **high-risk** use. Then "a qualified person must meaningfully review" each
  answer "before it is delivered", and the person must be told AI was used.
- **Excluded** from that: "general information or educational content, including explaining what a law
  says… without applying it to the individual's circumstances."
- Every consumer-facing chatbot must tell users they are talking to AI, at the start of each chat or in
  the interface.
- Consequence: the assistant explains what the laws say and cites them. It does not tell someone what to
  do in their own case or judge their chances. Ordinary people will often ask about their own situation,
  so this must be designed into the prompt, the UI and the evaluation (Phases 4 and 6).

**Infrastructure limits** (checked 2026-11-24):
- MongoDB Atlas free cluster: 512 MB including indexes; **at most 3 search + vector indexes in total**;
  100 operations/second; **paused after 30 days with zero connections**; aggregation pipelines ≤ 50 stages.
- Atlas Search has **no Georgian language analyzer** (43 languages, Georgian not among them). The fallback
  is a custom analyzer (standard tokenizer + `icuFolding`), which does no stemming. Georgian adds endings
  to words, so a plain keyword search will miss inflected forms. Must be measured in Phase 3.
- `$rankFusion` (built-in hybrid search) needs MongoDB 8.0+; one user reported it failing on a free
  cluster. Plan to merge vector and keyword results in our own code instead (reciprocal rank fusion, a
  few lines).
- **Why Atlas still fits** (re-checked 2026-11-24): ~3,000 articles → roughly 6–10k chunks. Georgian
  letters take 3 bytes each in UTF-8, so a chunk is ~4 KB of text, plus ~1.5 KB for a 384-number vector
  stored as packed float32 (`binData`; a plain number array would be ~3× bigger). That's ~50–100 MB with
  room for version history and 90 days of logs, well under 512 MB. We need 2 of the 3 allowed indexes
  (one vector, one keyword). The keyword field holds text with Georgian endings stripped by our own code
  (the same function runs on the question), so the missing analyzer doesn't matter. Vector and keyword
  results are merged in our code, so `$rankFusion` isn't needed. The daily job keeps the cluster from
  pausing. Phase 3 experiments run offline, so they don't need extra indexes.
  Reconsider only if: the app needs more than 3 indexes, traffic nears 100 operations/second, or storage
  passes ~300 MB.
- GitHub: in a public repository, **scheduled workflows are disabled automatically after 60 days without
  repository activity**, with no reliable notification.
- Vercel Hobby plan: **non-commercial personal use only** (fine for a free, ad-free portfolio project).
  Function time limit: docs disagree (60 s vs 300 s); check it against the measured answer time.

**LLM cost per question** (measured with Claude's free token-count endpoint on real Georgian law text).
Georgian is **~1.47 characters per token** (English ~4), so Georgian text costs ~3× more than English.
In the copyright law the median article is ~1,250 characters (~850 tokens) and the longest 10% are
5,000+ characters (~3,400 tokens).

Assumed typical question: system prompt + 8 retrieved chunks ≈ 9,000 input tokens; answer + thinking
≈ 2,000 output tokens. Range: 6k–15k input, 1k–3k output.

| model | price in / out per 1M tokens | typical question | range | per 1,000 questions |
|---|---|---|---|---|
| Claude Opus 5.5 | $4 / $20 | $0.076 | $0.04–0.12 | ~$76 |
| Claude Sonnet 5.5 | $2 / $10 | $0.038 | $0.02–0.06 | ~$38 |
| Claude Haiku 5.5 | $0.10 / $0.50 | $0.002 | $0.001–0.003 | ~$2 |

Prices from 2026-11-03. Prompt caching helps little here, because most input is the retrieved articles,
which change with every question. Evaluation is cheap: one run of 300 test questions costs about $25 on
Opus and under $1 on Haiku.

---

## Plan review (2026-11-24): what changed and why

The most important problems found in the first version of the plan:

1. **Usage policy.** Personal legal advice needs a lawyer to review every answer. The assistant is now
   designed to explain the law, not advise (Answer style decision; Phases 4 and 6).
2. **Laws that take effect later.** The daily job only acted when matsne published a new version. But a
   pending amendment becomes law on its date even if matsne publishes nothing that day. The job now also
   switches pending text on its effective date (Phase 5).
3. **"Compare every article against the official original" was circular**: we'd compare the parse with the
   same HTML it came from. Now the HTML and the PDF of the same version are parsed separately and compared.
   "Matches the table of contents" was replaced too: matsne pages have no table of contents to compare against.
4. **Silent truncation.** The search model reads at most 512 tokens. Longer chunks would be cut off without
   any error, and their endings would be unsearchable. Now a quality check.
5. **Test set too small and too easy.** With 100 questions, a score of 70% has a ±9-point uncertainty, so
   most comparisons in Phase 3 would be noise. Questions written from the article text also copy its
   words, which makes keyword search look better than it is. Now ~300 questions, an overlap check, a
   dev/test split and pooled relevance labels (Phase 2).
6. **The benchmark would change under our feet.** The live dataset updates as laws change, but a benchmark
   must stay fixed. Now the benchmark uses a frozen snapshot.
7. **Streaming vs. the citation check.** Streamed text reaches the user before the code can check its
   citations. Now citations are shown only after they pass the check (Phase 6).
8. **Keyword search for Georgian** is not available out of the box in Atlas (no Georgian analyzer).
9. **Silent outages.** GitHub stops scheduled jobs after 60 days of inactivity, and Atlas pauses idle free
   clusters. Now: an external "dead man's switch" alert and a "last checked" date in the app (Phase 5).
10. **Personal data in question logs.** People describe their own cases (names, ID numbers, debts,
    health). "No personal data stored" can't be promised; it has to be designed (Phase 6).
11. **Latin-script Georgian.** Many people type Georgian in Latin letters ("rogor gavtavisufldet"). The
    search model was trained on Georgian script and will likely fail on these. Now tested and handled.
12. **Effective dates per article are not available from matsne.** The record format now stores what we
    actually know (which consolidated version the text came from, and any stated future date) instead of
    `valid_from` dates we can't fill reliably.
13. **Querying in the app needs the search model at question time.** That was not planned. Now part of
    Phase 3's "can we afford to run the winner" check.

---

## Dataset design

### Records

Three record types. IDs are stable and readable so citations, diffs and test labels all use them.

```
law       law_id ("labor-code"), matsne_doc_id, title, document type, status on matsne,
          publication_date (date of the consolidated version), publication_index (matsne's number),
          fetched_at, raw_html_sha256, raw_pdf_sha256, parser_version

article   article_id ("labor-code:54.1" for Art. 54¹), law_id, number_display ("54¹"), sort_key,
          title, hierarchy (book / part / chapter titles), status (in_force / repealed),
          text (clean), removed_parts (parts marked ამოღებულია), amendment_refs (the footnotes
          naming amending laws, kept out of the text), pending [{text, effective_from}],
          cross_refs (other articles it mentions), text_sha256,
          first_seen_publication, last_seen_publication, source_url (link to that version)

chunk     chunk_id ("labor-code:54.1#2"), article_id, header (law title + hierarchy + article
          number and title), text, token_count (in the search model's tokenizer),
          embedding_model, embedding
```

What "version dates" means, honestly: matsne gives dates per **consolidated version of the whole law**,
not per article. So every article records which version its text came from, and when its text first
appeared in our history. When matsne states a future effective date for pending text, we store it.
The datasheet explains this.

### Quality checks (automatic unless marked; any failure blocks a release)

1. **Right document.** Each matsne document is the current act (not a repealed predecessor), is a law or
   code, and its ID is confirmed by Nika.
2. **Two independent copies agree.** The HTML and the PDF of the *same* consolidated version are parsed
   separately. The article lists must be identical, and each article's normalized text must match. Any
   difference is listed in the report and explained or fixed.
3. **No gaps in numbering.** Articles run in order, including inserted ones (54, 54¹, 54², 55). Every
   missing number is explained by a repealed marker.
4. **Nothing lost.** The extracted article text accounts for the whole document body, apart from headings
   and amendment footnotes (within a small, stated tolerance).
5. **Status markers counted and listed:** repealed articles (ძალადაკარგულია), removed parts
   (ამოღებულია), pending text with its effective date, Constitutional Court notes.
6. **Amendment footnotes separated** from the article text (they would pollute search and the text check).
7. **Clean characters.** Unicode NFC, normalized spaces, no control characters, no Latin look-alike
   letters inside Georgian words. The raw text is kept too.
8. **No chunk exceeds the search model's 512-token limit**, counted with its own tokenizer, header
   included. Long articles are split at numbered parts, then at lettered items (ა, ბ, გ…).
9. **Changes between versions are explained** (updates only): every added, removed or changed article
   is listed. A large unexplained drop in article count fails the run.
10. **Checked by eye (manual):** about 10 articles per law, risk-based: loosely matched in the PDF
    cross-check, pending text, repealed, inserted (superscript), removed parts, tables, the longest; random
    picks only to fill up. (Changed 2026-11-24 from 20 with half random: the HTML-vs-PDF check now covers
    what random picks used to catch.) Reviewed on the review page
    (https://claude.ai/artifact/39NNoyUYmozjvjPLumBCwz: matsne's official rendering next to ours, one-click
    verdicts); verdicts are copied into `quality/eye-check/` and the quality report.

### Datasheet
Sources and document IDs, version dates, download dates, method, the checks and their results, known
limitations (only these 7 laws, no subordinate acts, no court practice, consolidation delay), the
statement that **matsne.gov.ge is the authoritative source**, and the copyright / database-right note.

---

## Phases

### Phase 0: Scope and checks (done 2026-11-24, see "Phase 0 results")
- [x] Confirm the list of laws.
- [x] Copyright law (exclusion is Art. 8), matsne terms and robots rules.
- [x] LLM cost per question.
- [x] Usage policy and infrastructure limits (added in the review).

### Phase 1: The dataset
1. [x] `git init` (done 2026-11-24; GitHub repo still to create, `gh` isn't installed). Raw downloads
   (HTML + PDF, with date and hash) are archived in `data/raw/` with a manifest; all matsne requests go
   through `src/legal_ai/matsne.py` (12 s gap, robots rules enforced).
2. [~] **Find the 7 documents on matsne**: found, see [docs/matsne-structure.md](docs/matsne-structure.md).
   Waiting for Nika's confirmation of the IDs.
3. [x] **Study the page structure**: done, see [docs/matsne-structure.md](docs/matsne-structure.md).
   Main findings: two different markup families; pending text kept next to the current text, in
   brackets with its date; the PDF extracts cleanly, so the HTML ↔ PDF check works.
4. [x] **One law end to end first (Labor Code)** (done 2026-11-24; eye check passed, Nika): download →
   parse → all checks → chunks → embeddings → a quick search test. Result: all 9 automatic checks pass
   (93 articles; HTML and PDF agree on every one; 111 chunks, max 505 tokens). Report:
   `data/processed/labor-code/v29/report.md`. Eye check: 20/20 fine
   ([quality/eye-check/labor-code-v29.md](quality/eye-check/labor-code-v29.md)). The eye-check
   preparation also found matsne's "#" annotation marks in the text (fixed, new check added).
   Smoke test (5 Georgian questions, not an evaluation): the right article in the top 3 for 3 of 5;
   a Latin-script question failed completely, as expected.
   Code: `src/legal_ai/` (`build.py` runs everything: `uv run python -m legal_ai.build labor-code`).
5. [x] Then the other 6 laws, fixing the parser until every check passes (done 2026-11-24: all 7 laws
   pass all automatic checks; 3,294 articles, 445 repealed, 61 pending blocks, 3,783 chunks). One reader
   handles both markup families. Findings in [docs/matsne-structure.md](docs/matsne-structure.md).
   Eye checks passed (Nika, 2026-11-24, 10 articles each on the review page; files in
   `quality/eye-check/`). One flag (Civil Code Art. 172, the separate "Removed parts" list) was a
   misunderstanding: the data matches matsne. Consumer Rights, Entrepreneurs and Personal Data were
   checked quickly (1–3 s per article); the quality report should say so.
6. [x] Write the datasheet and the quality report (done 2026-11-25): [DATASHEET.md](DATASHEET.md) and
   [quality/REPORT.md](quality/REPORT.md) (generated: `uv run python -m legal_ai.quality_report`). Writing
   the report found 1,081 wrong spaces the checks had missed (next to punctuation, inside table cells);
   fixed, every change verified as whitespace only, check 7 extended so it can't recur.
- **Deliverable:** dataset v0 (local) with a quality report. **Done when** all checks pass for all 7 laws. **Phase 1 done 2026-11-25.**

### Phase 2: The test set
- **Size:** ~300 questions: ~240 answerable + ~60 not covered by these laws; at least 20 per law.
  Answerable ones: about two thirds with one clear article, one third needing several articles.
- **Not covered:** questions answered by subordinate acts, other laws or court practice, plus clearly
  off-topic ones. Correct answer: "not found in the laws I cover".
- **Written like ordinary people ask**, in everyday Georgian, often about a personal situation ("my employer
  didn't pay my last salary…"). This also tests the answer style rule.
- **Avoid copying the article's words:** Claude first writes a short real-life situation from the article,
  then the question from the situation. An automatic check measures how many of the question's words
  appear in the gold article; the most copied questions are rewritten.
- ~~Robustness subsets (~30 Latin-script, ~20 with typos)~~ **dropped (2026-11-29, Nika):** v1 expects questions
  in Georgian script; Latin input can be handled in the app later (detect it and ask to retype).
- **Review:** Nika approves / fixes / rejects each one on the review page, with a reason for rejections
  (about 1 minute each, several sittings).
- **Pooled labels:** after the first Phase 3 runs, Nika also judges the top 5 results of every system
  that aren't labeled yet. Otherwise a system that finds a correct article nobody labeled gets punished.
- **Split:** one third **dev** (for tuning k, chunking, prompts), two thirds **test** (used only for the
  final numbers).
- **Frozen:** the benchmark's corpus is a fixed snapshot of dataset v1; the labels refer to it.
- **Deliverable:** a verified test set (question, correct article(s), short correct answer, split, type).
- **Progress (2026-11-25):** drafting by API script (`src/legal_ai/qgen.py`, Claude Opus 5.5, effort high,
  prompts in `prompts/`, drafts with provenance and cost in `testset/drafts.jsonl`). Pilot: 22 questions
  (14 one-article, 4 several-article, 4 not covered) for $0.71, all evidence quotes found in the articles.
  Review page: https://claude.ai/artifact/57AGNN4NAtEHctmm9B21a1 (approve / fix / reject; verdicts in its
  `qverdicts` store). Seen before review, to fix with Nika's feedback: one question nobody would ask
  (Personal Data 56), multi-article questions repeating a single-article topic, "not covered" situations
  written in English. Full run (~300) estimated at ~$10.
  Pilot reviewed by Nika: 21 approved, 1 fixed (verdicts in `testset/verdicts.jsonl`). Full run: 179 of 300
  drafted ($5.64 total so far, 0 skipped, 0 evidence problems) when the API credit ran out; resumes with
  `uv run python -m legal_ai.qgen --plan full --limit-usd 10`. Still to draft: 121 (Admin Offences,
  Consumer Rights, Personal Data, Entrepreneurs, part of Civil Code). After review:
  `legal_ai.qfinalize` builds `testset/questions.jsonl` with the dev/test split.
  **Billing mix-up (2026-11-25):** the $5.64 was paid by an API key set globally in VS Code that belongs to
  neither of Nika's accounts (likely a company account); Nika is checking with its owner. The script now uses
  only `LEGAL_AI_ANTHROPIC_API_KEY` from the project's git-ignored `.env` (Nika's own key).
  **All 300 drafted (2026-11-25):** the remaining 121 were drafted in Claude Code (Team seat, no API bill) by 8
  helper agents from the same prompt and inputs (`src/legal_ai/qgen_session.py`; drafts marked
  `via: claude-code-session`), checked by the same code. 161 one-article, 79 several-article, 60 not covered.
  **Dataset fixes found by the drafting agents:** 678 old-format footnote lines in Admin Offences text (87
  repealed articles had text), footnotes in future text and in headings, a Constitutional Court note in Civil
  185 (now `court_notes`), and 3 Civil Code articles wrongly marked repealed (289⁵, 918, 1402: titles contain
  "ძალადაკარგულად"). All fixed with new checks; all 7 laws pass 10/10; Admin and Civil re-embedded; all
  238 evidence-backed drafts still verified against the fixed texts.
  **Reviewed (2026-11-25 to 29):** Nika reviewed all 300: 270 approved, 28 fixed (all Georgian grammar in the
  question: case endings, verb forms; ~1 in 10 drafts), 2 rejected (unnatural Georgian). Verified set:
  `testset/questions.jsonl`, 298 questions (159 one-article, 79 several-article, 60 not covered; every law ≥20),
  split 107 dev / 191 test (stratified, fixed seed). Robustness subsets dropped (see above). Pooled labels
  come after the first Phase 3 runs. **Phase 2 done 2026-11-29.**

### Phase 3: Search, measured one change at a time
- All experiments run offline in Python on the frozen snapshot (fast, free, and doesn't use up Atlas's 3
  indexes). Then the winner is measured once more through the real app path (Atlas + the query embedding
  as the app computes it) to confirm the numbers match.
- **Metrics** (article level: a hit means any chunk of a correct article): top-5 and top-20 recall,
  nDCG@10, MRR, with 95% confidence intervals and paired comparisons between systems.
- **Compare**, one change at a time:
  1. georgian-e5-small (with and without "query:/passage:" prefixes; it scored better without them on its
     original benchmark, so check here too)
  2. bge-m3 (the big model)
  3. keyword search (BM25) alone: plain words vs. simple Georgian ending-stripping
  4. hybrid: best embedding + keyword, merged with reciprocal rank fusion
  5. + reranker (bge-reranker-v2-m3)
  6. chunk choices: with/without header, chunk size, k
- **Expect domain shift:** georgian-e5-small was trained on Wikipedia and web text, never legal text.
  If bge-m3 wins clearly, report it honestly; that is a finding too.
- **Can we afford to run it?** The app must embed each question at question time:
  - georgian-e5-small: ONNX in a Vercel function (Transformers.js). Check that its vectors match Python's,
    and measure cold-start time.
  - bge-m3 / the reranker are too big for a free serverless function; they would need paid hosting.
    Price this before choosing them.
  - Keyword search in Atlas needs a custom analyzer (no Georgian one). If it does poorly, an in-app BM25
    over our ~10k chunks is a fallback.
- ~~Latin-script questions~~: out of scope for v1 (decision 2026-11-29); no test subset.
- **Progress (2026-11-29), dev split (85 answerable questions); full table in `experiments/RESULTS.md`:**
  - Corpus frozen in `benchmark/snapshot/` (3,756 chunks, manifest with versions and hashes). Harness:
    `src/legal_ai/retrieval.py` + `src/legal_ai/evalret.py` (per-article scoring, bootstrap CIs, paired tests).
  - nDCG@10: georgian-e5-small 0.52; with prefixes 0.51 (no gain, as on its original benchmark); without the
    chunk header 0.44 (the header matters). bge-m3 0.66 (clearly better, +0.14, CI +0.07…+0.22).
  - BM25: plain words 0.34; ending-stripping 0.39 (0.41 with final-vowel fix); first 5 letters 0.45; first 6
    letters 0.46 (best). Hybrid with e5 0.57 (+0.06, not significant); with bge-m3 0.62 (−0.04, n.s.).
  - Reranker (bge-reranker-v2-m3, Apache-2.0, top 30): e5 0.69, e5+BM25 0.72 (hit@5 0.86), bge-m3 0.72
    (hit@5 0.89), bge-m3+BM25 0.73. **After reranking, e5 and bge-m3 are not distinguishable** (e5+BM25 vs
    bge-m3: +0.004, CI −0.04…+0.05). The reranker is the big gain (+0.20 over e5 alone, significant).
  - Licenses: bge-m3 MIT, bge-reranker-v2-m3 Apache-2.0.
  - **Claude as reranker** (`src/legal_ai/llmrerank.py`, prompt `prompts/rerank.md`; measured in Claude Code with
    Opus, no API bill; a first run leaked the answer through task file names and was discarded): on the top 25 of
    e5+BM25, nDCG@10 **0.84**, hit@5 **0.91**, vs 0.72 / 0.86 for bge-reranker on the same candidates (+0.12,
    CI +0.07…+0.18). hit@5 equals the ceiling: in 77 of 85 questions a correct article was among the 25
    candidates, and Claude found it every time. The remaining misses are first-stage misses.
  - Seen by the reranking agents: chunks that split an article's note ("შენიშვნა:") leave the label in the previous
    chunk (Admin Offences 151); a possible chunking improvement, not a data error.
  - **50 candidates instead of 25** (2026-11-29, one change: list size; same e5+BM25 first stage and prompt).
    Ceilings measured first for free: e5+BM25 hit ceiling 77 → 79 of 85 at 50 (82 at 80); bge-m3+BM25 would reach
    81 at 40, 82 at 50. Result `llm-rerank-opus-session-n50`: nDCG@10 **0.878**, hit@5 **0.929** (= the new ceiling
    again), recall@5 0.890; vs 25 candidates +0.039 nDCG (CI +0.015…+0.068) and +0.051 recall@5, both significant.
    A longer list did not distract Claude. Cost: prompts twice as long (~54k chars per question), ~1.5M Team tokens.
  - Seen by the reranking agents (not fixed): long articles split into chunks sometimes reach the reranker only as
    a later part (Civil 245 ¶6–7), so the rule's paragraph can be missing; some questions' key article is absent
    from all 50 candidates (e.g. personal-data:33, civil-code:395, consumer-rights:25).
  - **Haiku as reranker** (2026-11-29, free: Haiku subagents on the Team seat, same 50-candidate tasks and
    instructions as Opus): nDCG@10 **0.835**, hit@5 **0.906**, recall@5 0.855. vs Opus −0.044 nDCG (CI −0.08…−0.01,
    significant), hit@5 −0.024 (n.s.); vs bge-reranker +0.119 nDCG (CI +0.07…+0.17, significant). Caveat: the
    agents often judged from the first few hundred characters of each passage (task files are 40–190 KB), so a
    single API call that sees every passage whole may do as well or better; confirm with the API in Phase 4.
  - **Setup chosen (2026-11-29):** georgian-e5-small + BM25 (first 6 letters), RRF k=60, top 50 chunks → Claude
    Haiku 5.5 reranks (prompt `prompts/rerank.md`). Not pursued: bge-m3 first stage (+3 ceiling, needs a server),
    chunking fixes (move to v1.1; they change the corpus). Answers of each LLM run are kept in
    `experiments/llmrerank/archive/<run>--<split>/`.
  - **Final test run (2026-11-29, 153 answerable test questions, each method run once):**

    | method | nDCG@10 | hit@5 |
    |---|---|---|
    | BM25, first 6 letters / first 5 letters | 0.360 / 0.394 | 0.464 / 0.484 |
    | georgian-e5-small | 0.456 | 0.588 |
    | e5 + BM25 (RRF) | 0.500 | 0.595 |
    | bge-m3 | 0.618 | 0.771 |
    | bge-reranker on e5 + BM25 | 0.666 | 0.791 |
    | bge-reranker on bge-m3 + BM25 | 0.699 | 0.817 |
    | **Haiku on top 50 of e5 + BM25 (chosen)** | **0.799** | **0.869** |

    Haiku vs bge-reranker on the same candidates: +0.133 nDCG (CI +0.09…+0.18); vs the best non-LLM method:
    +0.101 (CI +0.05…+0.16); both significant. Ceiling: a correct article is in the 50 candidates for 138 of
    153 questions, and Haiku put one in the top 5 for 133. Dev → test drops are similar for all methods
    (Haiku 0.835 → 0.799, bge-reranker 0.715 → 0.666). Honest note: on test, BM25 with 5 letters beat the
    6 letters chosen on dev (0.394 vs 0.360); the hybrid keeps the dev choice.
  - Seen while reranking (v1.1): future versions that only say "(ამოღებულია)" are indexed as their own chunks
    (Civil 661–663) and take candidate slots; leave them out of the search index.
  - **Pooled labels** (`src/legal_ai/pool.py`, prompt `prompts/pool_judge.md`): pool = articles Haiku and Opus
    chose + top 3 of bge-reranker on bge-m3 + BM25, not already labelled: 840 articles for 238 questions (top 5 of
    five systems would have been 2,580). Claude (Opus) pre-judges yes/partly/no; Nika reviews the yes/partly
    ones; only his approvals become labels; all runs are then re-scored (`experiments/RESULTS-pooled.md`).
  - **Pooled labels done (2026-11-30):** Claude judged the 840 pooled articles: 43 yes, 172 partly (answerable
    without it: recorded in `experiments/pool/partly.json`, not labelled), 625 no. Nika reviewed the 43 and
    approved all (the review page failed to save because its IDs contained "|", which the store rejects; he
    confirmed in chat; recorded in `testset/pool_verdicts.jsonl`; page fixed). 43 extra correct articles for 40
    questions in `testset/pooled.jsonl`. Re-scored (`experiments/RESULTS-pooled.md`), test nDCG@10: Haiku 0.799
    → 0.816, best bge-reranker 0.699 → 0.718, bge-m3 0.618 → 0.635, e5 0.456 → 0.459; every system rises a
    little and the ranking and gaps hold, so the pool did not favour the LLM.
  - **MTEB packaging** (`src/legal_ai/mteb_export.py` → `benchmark/mteb/`): 2,852 article documents, 238 queries
    (85 dev / 153 test), qrels with original + pooled labels (134 / 235 pairs), checksums in `info.json`.
  - Next: app-path check (e5 in the app's runtime), then the MTEB submission and Phase 4.
- **Deliverable:** a results table (including failures), and the test set packaged as an MTEB-style
  retrieval task.

### Phase 4: Answers (deferred, decision 2026-11-30)
Not part of the free v1 (option A). Kept as the plan for a later assistant; the retrieval half is done
(Phase 3: e5 + BM25 top 50 → Claude Haiku rerank).

- **Rules for the LLM:**
  - Answer only from the retrieved articles; cite an article for every claim.
  - Explain what the laws say. Don't tell the user what to do in their own case, and don't judge their
    chances. For personal situations: explain the relevant rules in general terms and suggest a lawyer
    or Georgia's free Legal Aid Service.
  - Say "I couldn't find this in the laws I cover" when the answer isn't there. Mention that subordinate
    acts and court practice aren't covered when that matters.
- **Citation format:** the model writes markers like `[[labor-code:37]]`. Code parses them.
- **Code check:** every cited article must be among the retrieved ones; otherwise the answer is flagged
  or regenerated. Links are built from the database, never from the model's text.
- **Measure** (on dev while tuning, test for final numbers):
  - correctness (Nika grades a sample; an LLM grader only after it agrees with Nika's grades)
  - citation validity (must be 100%, enforced by code) and citation **support** (does the cited article
    actually say that?)
  - correct refusals on "not covered" questions, and wrong refusals on answerable ones
  - **advice-style violations** (telling the user what to do in their case): target 0
  - Georgian language quality (Nika)
  - latency (p50/p90, against Vercel's limit) and real cost per answer (from API usage numbers)
- **Models:** Haiku 5.5, Sonnet 5.5 and Opus 5.5 at low/medium effort. Handle the API's `refusal` stop
  reason (show a polite message).
- **Deliverable:** answer prompt + results table; model choice made.

### Phase 5: Automatic updates
**v1 design (2026-11-30, static site):** a daily GitHub Action fetches the 7 laws' current pages (≥12 s apart);
if a law has a new consolidated version it downloads the PDF, runs `build` (all checks) and `embed`, and on
success rebuilds `web/data` and commits; the host redeploys. Every day it also rebuilds `web/data` so that
future versions whose date has come are shown as in force, and updates the "last checked" date. A failed
check changes nothing and opens a GitHub issue. Needs: a GitHub repo, the latest `data/processed` version of
each law kept in the repo (~27 MB) so the job can compare versions, and a decision on check 10 (the eye check)
for automatic updates. The section below is the original database-based design.

**Built (2026-11-30).** Decision: a new version goes live automatically when checks 1–9 pass; the job opens a
GitHub issue asking Nika for the eye check (check 10). `src/legal_ai/update.py` + `.github/workflows/daily-update.yml`
(daily 07:17 Tbilisi, also runnable by hand; actions pinned to commits; CPU-only PyTorch on Linux). A failed check
keeps the old version and opens a "blocked" issue; an error opens an "error" issue (one per title). The site's
"last checked" date moves only when all 7 laws were checked; future versions whose date has come show as in force.
Known source typos now carry forward to later versions (check 7 still matches the exact text and article).
- **First real run found Admin Offences v643 (25/11/2026)** and blocked it: three new future articles
  (179¹⁰–179¹², wine labels and certificates, in force 1 June 2027) came as one paragraph with the heading link,
  the text and the closing "(ამოქმედდეს …)]" separated only by line breaks. Parser fix (`_split_heading`): such a
  paragraph is split into the heading and its text. Regression: all 6 other laws rebuilt byte-identical, and the
  published v642 re-parsed identical (the first two attempts were not: a chapter heading and Art. 223 / 44² showed
  where the split must not apply). v643 then passed checks 1–9 and was published through the job.

The website never redeploys for law changes: it reads laws from the database at question time.
A separate script runs daily on GitHub Actions:

```
1. for each law (7 requests, ≥10 s apart): is there a new consolidated version on matsne?
     yes → download (HTML + PDF) → parse → all quality checks
             fail → change nothing, open a GitHub issue / send an alert
             pass → write the new version's chunks (embedding only changed articles),
                    wait until Atlas's search indexes include them,
                    then switch the law's "active version" pointer in one write
                    (old version kept with "valid until <date>"; rollback = switch back)
2. for every article with pending text whose effective date is today or earlier:
     switch it to in force, even if matsne published nothing new
3. ping the dead man's switch (e.g. healthchecks.io, free): if no ping arrives for 2 days, alert
```

- Search queries filter on the active version, so users never see a half-written update.
- The app shows "laws last checked on <date>", and a warning banner if that's more than 3 days ago.
  Together with the dead man's switch, this covers GitHub disabling the schedule and Atlas pausing.
- Every answer shows the version date of the articles it cites.
- The disclaimer mentions that consolidated versions can appear a few days after an amendment.
- Hugging Face: a weekly, **versioned** dataset release (one tag per snapshot, with a changelog). The
  benchmark stays pinned to its frozen snapshot.
- When an article used as a correct answer in the app's own eval set changes, flag that question for review.

### Phase 6: The app
**v1 (decision 2026-11-30): static search site, no server, no database, no LLM.**
- Search runs in the browser: the question is embedded with georgian-e5-small-lite (8-bit ONNX,
  Transformers.js); chunk vectors are precomputed with the full model and shipped as 8-bit integers; BM25
  (first 6 letters) is built in the browser; the two are fused with RRF (k=60). App-path check
  (`src/legal_ai/apppath.py`, `experiments/apppath/RESULTS.md`): test nDCG@10 0.509 vs 0.500 in Python, so
  the browser setup loses nothing (embedding chunks with the lite model instead would cost ~0.02).
- Results grouped by article, each with law, article number and title, status, version date and a link to
  that version on matsne; the full article opens in the page. Notice: "this shows what the law texts say;
  it is not legal advice" and how fresh the data is. Non-Georgian input gets a short Georgian/English note.
- Daily updates (Phase 5) rebuild the data files and commit them; the host redeploys.
- No question logs and no cookies: questions never leave the visitor's browser (privacy section below
  applies only if an assistant is added later).

**Built (2026-11-30):** `web/` (index.html, app.js, search.js, style.css) + `web/data/` from
`uv run python -m legal_ai.webdata` (3,735 chunks; 21 future repeal-only versions left out; ~1.4 MB vectors,
~1 MB gzipped search text, one article file per law). End-to-end check with the real site code
(`uv run python -m legal_ai.apppath --site`): test nDCG@10 0.504, hit@5 0.608 (Python 0.500 / 0.595).
Headless Chrome smoke test (`experiments/apppath/smoke.mjs`, desktop + phone): first search ~9 s including
the one-time model download, later searches ~40 ms, no page errors. Example questions on the page were
chosen from ones that find the right article (an online-return example did not and was replaced).
Hosted on Vercel (https://georgian-legal-search-web.vercel.app, root directory `web`), deployed on every push.
Open: Nika's read of the Georgian UI text.

**AI rewrite (2026-11-30, option 2 light).** Story-style questions ("a car hit me, he doesn't answer the phone")
contain no legal words, so neither the free search nor bge-m3 + reranker found the right articles (Civil 999,
1008 not in the top 100). Claude Haiku 5.5 rewrites the question into legal wording (`prompts/rewrite.md`,
`src/legal_ai/rewrite.py`, server code `web/api/rewrite.js`); the page searches with the question and the
rewrite and fuses them, the rewrite's lists counted twice. Dev (85): nDCG@10 0.558 → 0.713, hit@5 0.69 → 0.81;
first run failed because Haiku 5.5 thinks by default and a 200-token cap left 37 of 85 answers empty (fixed:
thinking disabled, stop_reason checked). **Test (153, run once): nDCG@10 0.504 → 0.701 (+0.196, CI +0.145…
+0.247), hit@5 0.61 → 0.85** (pooled labels: 0.709 / 0.86). Cost ~$0.00014 and ~1.6 s per search. Limits:
prepaid credit with auto-reload off (hard cap), 30 requests per visitor per 10 min, other sites refused, no
logs. Any failure or >6 s falls back to the free search. The page says that questions go to Anthropic.

The rest of this phase describes the assistant version (deferred):
- Next.js chat interface in Georgian, streaming answers. Citations appear as clickable chips only
  **after** the citation check passes at the end of the answer.
- Clickable citations: the article text, its version date, and a link to that version on matsne.
- At the start of each chat: **"You're talking to an AI"**, plus "this explains what the laws say; it is
  not legal advice". Non-Georgian questions get a polite message in Georgian and English.
- **Cost and abuse protection:**
  - Hard cap: prepaid Anthropic credits with auto-reload off (and a Console spend limit if available).
  - A daily budget counter in the app (one atomic database update per question). When it's reached,
    the app says "try again tomorrow".
  - Per-IP rate limit, a bot check (e.g. Cloudflare Turnstile), maximum question length, a `max_tokens`
    cap, and on-topic questions only.
- **Security:**
  - API key and database passwords only in server environment variables (Vercel / GitHub secrets).
  - The app connects with a **read-only** database user; only the update job has write access.
  - Atlas network access must probably allow all IPs (Vercel and GitHub use changing IPs), so strong
    passwords and least privilege matter.
  - Render answers as sanitized Markdown (no raw HTML) to prevent script injection.
  - Pin dependency versions and GitHub Action versions.
- **Privacy** (question logs):
  - Users are told before they ask that questions are logged and sent to Anthropic (USA) to produce answers.
  - Before storing, remove 11-digit personal numbers, phone numbers and emails. Don't store IP addresses
    with the logs. Delete logs after 90 days.
  - Before launch, check what Georgia's Law on Personal Data Protection (one of our 7 laws) requires,
    including for sending data abroad.
- Vercel Hobby plan: keep it free and non-commercial (no ads or paid features).

### Phase 7: Publish
**Progress (2026-11-30):** licenses decided (code MIT, our additions CC BY 4.0; LICENSE + README). Datasets
published (decision: publish now, email in parallel): https://huggingface.co/datasets/nkatsitadze/georgian-laws
(3,297 articles, current versions) and https://huggingface.co/datasets/nkatsitadze/georgian-legal-retrieval
(MTEB layout: corpus 2,852, queries 238, qrels dev 134 / test 235, plus all 298 questions); built by
`src/legal_ai/hf_release.py`, both load with `datasets` from the Hub. The daily job re-uploads georgian-laws when a
law changes (needs the GitHub secret HF_TOKEN). MTEB task file + check in `benchmark/mteb_task/` (georgian-e5-small
test nDCG@10 0.4547 through mteb itself); the pull request goes from Nika's account (steps in its README).
Decision (2026-11-30): **no email to the Legislative Herald and no MTEB pull request** (Nika). The draft stays in
`docs/legislative-herald-email.md`, unused; the cards now say only that any part will be removed on objection.
The MTEB task file stays in the repo for anyone who wants to run it.
Open: HF_TOKEN secret; demo video and portfolio post.

- Re-verify the positioning claims (see top).
- Dataset on Hugging Face: datasheet, license note (law texts not copyrighted; our additions CC BY 4.0
  or as decided), database-right note, snapshot date.
- Benchmark: follow MTEB's guide for adding a dataset; the frozen snapshot and labels on Hugging Face.
- Code on GitHub; project page + post on the portfolio; short demo video.

---

## Risks

| risk | impact | mitigation | phase |
|---|---|---|---|
| Assistant gives personal legal advice | breaks Anthropic's usage policy; harm to users | information-only answer style, prompt rules, "advice-style violation" metric, AI disclosure | 4, 6 |
| Wrong or made-up legal answers | users rely on wrong law | answer only from retrieved articles, citation check in code, support check in eval, refusals, disclaimer | 4 |
| Pending amendments shown as current, or switched late | wrong law shown | study matsne's markup first, store pending text with dates, daily date-based switch | 1, 5 |
| Missing or wrong articles | dataset worthless for law | HTML vs PDF cross-check, numbering and coverage checks, eye check; failures block release | 1 |
| Wrong document picked (repealed predecessor) | whole law wrong | check status on matsne, Nika confirms IDs | 1 |
| Chunks silently cut at 512 tokens | parts of articles unsearchable | token-count check on every chunk | 1 |
| Test set too small or too easy | false conclusions in Phase 3 | ~300 questions, overlap check, pooled labels, dev/test split, confidence intervals | 2, 3 |
| Benchmark labels go stale as laws change | benchmark breaks | frozen snapshot for the benchmark | 2, 7 |
| Search model weak on legal text | poor retrieval | compare with bge-m3, keyword and hybrid; report honestly | 3 |
| Georgian keyword search weak (no analyzer) | hybrid gives little | measure; ending-stripping or in-app BM25 | 3 |
| Can't afford to run the best search setup | demo slower or costly | "can we afford it" check before choosing | 3 |
| Latin-script questions fail | users typing in Latin letters get bad answers | out of scope for v1 (Nika, 2026-11-29); later: detect Latin input in the app and ask to retype | 6 |
| Update job stops silently | outdated law shown as current | dead man's switch, "last checked" date and banner | 5 |
| Half-applied update | mixed old/new text | write new version first, switch pointer after indexing | 5 |
| matsne changes its page layout | parser breaks | checks fail closed, alert, nothing changes | 5 |
| matsne's database right (Art. 54) | takedown request | only 7 laws, ≥10 s between requests, no search pages; optionally ask for a written OK | 1, 5, 7 |
| API cost abuse / bots | budget drained | prepaid hard cap, daily counter, rate limit, bot check | 6 |
| Leaked keys or database write access | data tampered, costs | server-only secrets, read-only app user, pinned dependencies | 6 |
| Personal data in logs | privacy-law exposure | notice, scrubbing, no IPs, 90-day deletion, check Georgian law | 6 |
| Script injection via model output | user's browser attacked | sanitized Markdown rendering | 6 |
| Free tiers change (Atlas, Vercel, GitHub) | app breaks or costs money | limits written down here; monitoring | 5, 6 |

Rough size: **4–6 weeks part-time** (up from 2–4, because of the larger test set and the extra checks).
Phases 1–3 alone (dataset + benchmark + measured search) are already a publishable result.
