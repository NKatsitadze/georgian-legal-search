"""Build the two Hugging Face dataset folders (Phase 7) in release/ (git-ignored), and optionally upload them.

    uv run python -m legal_ai.hf_release            # build release/georgian-laws and release/georgian-legal-retrieval
    uv run python -m legal_ai.hf_release --upload   # also upload to huggingface.co/datasets/nkatsitadze/...

georgian-laws            the site's laws (webdata.LAWS) split by article, current consolidated versions (follows the
                         daily updates)
georgian-legal-retrieval the frozen benchmark in MTEB/BEIR format (corpus, queries, qrels with pooled labels), plus
                         all 298 verified questions with their reference answers

Licenses (decision 2026-11-30): code MIT; our own additions (questions, labels, metadata) CC BY 4.0. The law texts
are not protected by copyright (Law on Copyright and Neighbouring Rights, Art. 8(1)(a)).
"""

from __future__ import annotations

import argparse
import json
import shutil
from datetime import date

from .build import PROCESSED, ROOT
from .webdata import LAWS, latest

OUT = ROOT / "release"
HF_USER = "nkatsitadze"
REPO = "https://github.com/NKatsitadze/georgian-legal-search"
SITE = "https://georgian-legal-search-web.vercel.app"
LAW_FIELDS = ["law_id", "matsne_id", "title", "number", "doc_type", "adopted", "publication_index", "publication_date",
              "versions_count", "fetched_at", "raw_html_sha256", "raw_pdf_sha256", "parser_version"]
QUESTION_FIELDS = ["id", "question", "answer", "gold", "kind", "nc_kind", "style", "law_id", "split", "evidence"]


def _jsonl(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _write_jsonl(path, rows) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return len(rows)


ATTRIBUTION = ("Source of the law texts: Legislative Herald of Georgia (საქართველოს საკანონმდებლო მაცნე), "
               "[matsne.gov.ge](https://matsne.gov.ge). Every article links to the exact consolidated version it was "
               "taken from. The texts are unchanged, including matsne's own typos.")

def legal(n_laws: int) -> str:
    """The legal note; `n_laws`: how many laws that dataset takes (the benchmark stays on the 7 laws of v1)."""
    return f"""**Legal status.** Laws and other official documents are not protected by copyright in Georgia (Law on
Copyright and Neighbouring Rights, Art. 8(1)(a)). matsne.gov.ge, as a database maker, holds a separate database
right (Art. 54); this dataset takes {n_laws} laws, an insubstantial part of that collection, which lawful users may
extract and re-use (Art. 55(1)). If the Legislative Herald objects to any part, we will remove it. Our own additions (structure, metadata, questions, labels) are licensed CC BY 4.0; the code is
MIT. This is the project's reading of the law, not legal advice."""

NOT_ADVICE = ("**Not legal advice.** The data shows what the law texts say. It does not tell anyone what to do in "
              "their own case. Only the official text on matsne.gov.ge has legal force.")


def laws_release() -> None:
    out = OUT / "georgian-laws"
    if out.exists():
        shutil.rmtree(out)
    articles, chunks, laws, rows = [], [], [], []
    for law_id in LAWS:
        d = latest(law_id)
        law = json.loads((d / "law.json").read_text(encoding="utf-8"))
        laws.append({k: law.get(k) for k in LAW_FIELDS})
        arts = _jsonl(d / "articles.jsonl")
        for a in arts:
            articles.append({"law_id": law_id, "law_title": law["title"], **{k: v for k, v in a.items() if k != "law_id"}})
        cs = _jsonl(d / "chunks.jsonl")
        chunks += cs
        rows.append(f"| {law['title']} | {law_id} | [{law['matsne_id']}](https://matsne.gov.ge/ka/document/view/"
                    f"{law['matsne_id']}?publication={law['publication_index']}) | {law['publication_index']} | "
                    f"{law['publication_date']} | {len(arts):,} | {sum(a['status'] == 'in_force' for a in arts):,} | "
                    f"{sum(a['status'] == 'repealed' for a in arts):,} | {sum(a['status'] == 'pending' for a in arts):,} |")
    _write_jsonl(out / "data" / "articles.jsonl", articles)
    _write_jsonl(out / "data" / "chunks.jsonl", chunks)
    _write_jsonl(out / "data" / "laws.jsonl", laws)
    card = f"""---
language:
- ka
license: cc-by-4.0
pretty_name: Georgian laws ({len(laws)} laws, split by article)
task_categories:
- text-retrieval
- question-answering
tags:
- legal
- law
- georgian
- rag
size_categories:
- 1K<n<10K
configs:
- config_name: default
  data_files:
  - split: train
    path: data/articles.jsonl
- config_name: chunks
  data_files:
  - split: train
    path: data/chunks.jsonl
- config_name: laws
  data_files:
  - split: train
    path: data/laws.jsonl
---

# Georgian laws, split by article

{len(laws)} Georgian laws from their official consolidated texts, one record per article, with version dates, status
(in force / repealed / not yet in force), future text with its effective date, amendment footnotes and a link to
the exact version on matsne.gov.ge. Built for search and retrieval-augmented generation (RAG) in Georgian.

Snapshot built {date.today().isoformat()}. The project checks matsne daily and republishes this dataset when a law
changes and passes all automatic quality checks.

| law | id | matsne | version | consolidated | articles | in force | repealed | future only |
|---|---|---|---|---|---|---|---|---|
""" + "\n".join(rows) + f"""

{ATTRIBUTION}

## Configs

- `default` ({len(articles):,} rows): one article each. Main fields: `article_id` (e.g. `labor-code:54.1` for
  Art. 54¹), `law_id`, `law_title`, `number_display`, `title`, `hierarchy` (book / chapter headings), `status`,
  `text` (one numbered part or item per line; footnotes and removed parts kept out), `pending` (future text:
  `[{{text, effective_from, replaces_article}}]`), `removed_parts`, `amendment_refs`, `court_notes`, `annotations`,
  `publication_index`, `publication_date`, `source_url`, `text_sha256`.
- `chunks` ({len(chunks):,} rows): search-ready chunks (`header` + `text`, at most 512 tokens of the
  georgian-e5-small tokenizer), long articles split at part boundaries, future text as separate chunks.
- `laws` ({len(laws)} rows): which matsne document and version each law comes from, with fingerprints of the downloaded files.

Full field reference: [DATASHEET.md]({REPO}/blob/main/DATASHEET.md).

## How it was made and checked

Downloaded politely from matsne.gov.ge (only these documents, at least 10 seconds apart, never the search pages),
parsed from HTML, and cross-checked against matsne's PDF of the same version. Every version must pass 9 automatic
checks before it is published: right document, HTML and PDF agree, no gaps in numbering, nothing lost, status
markers understood, footnotes separated, clean characters, chunks fit the model, changes since the previous
version explained. A person also checks a sample of articles by eye against matsne for every version (check 10).
Quality report: [quality/REPORT.md]({REPO}/blob/main/quality/REPORT.md).

## Limitations

- Only these {len(laws)} laws: no subordinate acts, no court practice.
- Consolidated versions can appear on matsne a few days after an amendment is adopted.
- matsne's own typos are kept as published (listed in `quality/source-typos.json` in the repository).

{legal(len(laws))}

{NOT_ADVICE}

## Related

- Benchmark built on it: [{HF_USER}/georgian-legal-retrieval](https://huggingface.co/datasets/{HF_USER}/georgian-legal-retrieval)
- Search site: {SITE}
- Code: {REPO}
- Search model: [nkatsitadze/georgian-e5-small](https://huggingface.co/nkatsitadze/georgian-e5-small)
"""
    (out / "README.md").write_text(card, encoding="utf-8")
    print(f"georgian-laws: {len(articles):,} articles, {len(chunks):,} chunks, {len(laws)} laws -> {out.relative_to(ROOT)}")


def retrieval_release() -> None:
    out = OUT / "georgian-legal-retrieval"
    if out.exists():
        shutil.rmtree(out)
    src = ROOT / "benchmark" / "mteb"
    for f in ("corpus.jsonl", "queries.jsonl"):
        (out / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src / f, out / f)
    # qrels as JSON lines too: with .tsv next to .jsonl, the datasets library read every file in the repo as CSV
    # (and lost rows). Same columns as the BEIR/MTEB qrels: query-id, corpus-id, score.
    for split in ("dev", "test"):
        head, *rows = (src / "qrels" / f"{split}.tsv").read_text(encoding="utf-8").splitlines()
        cols = head.split("\t")
        _write_jsonl(out / "qrels" / f"{split}.jsonl",
                     [{**dict(zip(cols[:2], r.split("\t")[:2])), "score": int(r.split("\t")[2])} for r in rows if r])
    info = json.loads((src / "info.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "benchmark" / "snapshot" / "manifest.json").read_text(encoding="utf-8"))
    qs = [{k: q.get(k) for k in QUESTION_FIELDS} for q in _jsonl(ROOT / "testset" / "questions.jsonl")]
    _write_jsonl(out / "extras" / "questions.jsonl", qs)
    versions = ", ".join(f"{l['law_id']} v{l['version']} ({l['consolidated']})" for l in manifest["laws"])
    s = info["splits"]
    card = f"""---
language:
- ka
license: cc-by-4.0
pretty_name: Georgian legal retrieval benchmark
task_categories:
- text-retrieval
task_ids:
- document-retrieval
tags:
- legal
- georgian
- mteb
- retrieval
size_categories:
- 1K<n<10K
configs:
- config_name: default
  data_files:
  - split: dev
    path: qrels/dev.jsonl
  - split: test
    path: qrels/test.jsonl
- config_name: corpus
  data_files:
  - split: corpus
    path: corpus.jsonl
- config_name: queries
  data_files:
  - split: queries
    path: queries.jsonl
- config_name: questions
  data_files:
  - split: train
    path: extras/questions.jsonl
---

# Georgian legal retrieval benchmark

Everyday questions in Georgian, as ordinary people ask them, and the articles of Georgian law that answer them.
The task: given a question, find the right article among {info['documents']:,} articles of 7 laws.

- **Corpus:** {info['documents']:,} articles (current text of each article) from a frozen snapshot
  ({info['snapshot']}): {versions}.
- **Queries:** {s['dev']['queries'] + s['test']['queries']} questions with at least one correct article,
  {s['dev']['queries']} dev (for tuning) and {s['test']['queries']} test (for final numbers).
- **Relevance labels (qrels):** {s['dev']['relevant_pairs']} dev and {s['test']['relevant_pairs']} test question-article
  pairs, including {info['pooled_labels']} extra correct articles found by pooling (below).
- **`questions` config:** all 298 verified questions, also the 60 that our 7 laws do not cover (for testing
  whether a system admits it has no answer), with reference answers and the quoted evidence.

{ATTRIBUTION}

## How the questions were made

Claude drafted each question from a real-life situation built on a sampled article (single-article and
multi-article questions; personal and general style; questions deliberately not covered by these laws), had to quote
the supporting text exactly (checked in code), and word overlap with the article was measured to avoid questions
that copy the law's wording. **Every question was then reviewed by a person** (approve, fix or reject) on a review
page; only approved or fixed questions are included (298 of 300). The dev/test split is stratified by law and type.

**Pooled labels.** A question is written from one article, but another article may answer it just as well. The
results of several systems (two LLM rerankers and a cross-encoder) that were not already labelled (840 articles)
were judged by Claude; the 43 it judged fully correct were confirmed by a person and added to the labels.

## Results (test split, 153 questions, labels including pooling)

| system | nDCG@10 | hit@5 |
|---|---|---|
| BM25 (words cut to 6 letters) | 0.357 | 0.490 |
| [georgian-e5-small](https://huggingface.co/nkatsitadze/georgian-e5-small) | 0.459 | 0.614 |
| georgian-e5-small + BM25 (reciprocal rank fusion) | 0.508 | 0.627 |
| BAAI/bge-m3 | 0.635 | 0.797 |
| bge-reranker-v2-m3 on bge-m3 + BM25 | 0.718 | 0.843 |
| Claude Haiku 5.5 rewrites the question into legal terms, then e5 + BM25 | 0.709 | 0.856 |
| Claude Haiku 5.5 reranks the top 50 of e5 + BM25 | 0.816 | 0.876 |

Scoring is per article (a hit is any part of a correct article). All runs, confidence intervals and failures:
[experiments/RESULTS-pooled.md]({REPO}/blob/main/experiments/RESULTS-pooled.md).

## Limitations

- Questions were drafted by an LLM from the articles, then reviewed by one person; real users phrase things
  differently (story-like questions are harder: see the rewrite result above).
- Long articles are single documents here; models with a short input limit see only their beginning.
- The snapshot is frozen: labels refer to the law versions above, not to later amendments.

{legal(7)}

{NOT_ADVICE}

## Related

- The laws dataset (kept up to date): [{HF_USER}/georgian-laws](https://huggingface.co/datasets/{HF_USER}/georgian-laws)
- Search site: {SITE}
- Code, prompts and every experiment: {REPO}
"""
    (out / "README.md").write_text(card, encoding="utf-8")
    print(f"georgian-legal-retrieval: {info['documents']:,} documents, {len(qs)} questions -> {out.relative_to(ROOT)}")


def upload(names=("georgian-laws", "georgian-legal-retrieval")) -> None:
    from huggingface_hub import HfApi
    api = HfApi()  # token from HF_TOKEN (the daily workflow) or the local login
    for name in names:
        repo = f"{HF_USER}/{name}"
        api.create_repo(repo, repo_type="dataset", exist_ok=True)
        api.upload_folder(folder_path=str(OUT / name), repo_id=repo, repo_type="dataset",
                          commit_message=f"Release {date.today().isoformat()}")
        print(f"uploaded https://huggingface.co/datasets/{repo}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upload", action="store_true")
    args = ap.parse_args()
    laws_release()
    retrieval_release()
    if args.upload:
        upload()


if __name__ == "__main__":
    main()
