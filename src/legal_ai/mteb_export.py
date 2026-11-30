"""Package the benchmark in the MTEB / BEIR retrieval format: benchmark/mteb/.

    uv run python -m legal_ai.mteb_export

Writes:
  corpus.jsonl    one document per article: {"_id", "title", "text"} (current text; an article that exists only
                  as a future version gets that text, marked)
  queries.jsonl   {"_id", "text"}: every verified question that has at least one correct article
                  ("not covered" questions have no relevant document, so retrieval benchmarks leave them out)
  qrels/dev.tsv, qrels/test.tsv   query-id, corpus-id, score (1 = correct); original labels plus the pooled
                  labels Nika approved (testset/pooled.jsonl), if any

Documents are whole articles because the benchmark scores at article level (a hit is any part of a correct
article). Models with a short input limit see only the start of long articles; that is part of the task.
"""

from __future__ import annotations

import hashlib
import json

from . import evalret as E
from .build import ROOT
from .pool import POOLED, article_texts

OUT = ROOT / "benchmark" / "mteb"
SNAP = ROOT / "benchmark" / "snapshot"


def _jsonl(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _write(path, rows) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    path.write_text(data, encoding="utf-8")
    return hashlib.sha256(data.encode()).hexdigest()


def export() -> None:
    meta = {a["article_id"]: a for a in _jsonl(SNAP / "articles.jsonl")}
    laws = {l["law_id"]: l["title"] for l in json.loads((SNAP / "manifest.json").read_text())["laws"]}
    texts = article_texts()
    corpus = [{"_id": aid, "title": f"{laws[meta[aid]['law_id']]}, მუხლი {meta[aid]['number_display']}. "
                                    f"{meta[aid]['title']}", "text": t["text"]}
              for aid, t in texts.items()]
    extra = {r["id"]: r["extra_gold"] for r in _jsonl(POOLED)} if POOLED.exists() else {}
    qs = E.load_questions("all")
    queries = [{"_id": q["id"], "text": q["question"]} for q in qs]
    ids = {d["_id"] for d in corpus}
    sums = {"corpus.jsonl": _write(OUT / "corpus.jsonl", corpus), "queries.jsonl": _write(OUT / "queries.jsonl", queries)}
    counts = {}
    for split in ("dev", "test"):
        rows = ["query-id\tcorpus-id\tscore"]
        for q in qs:
            if q["split"] != split:
                continue
            for a in dict.fromkeys(q["gold"] + extra.get(q["id"], [])):
                assert a in ids, f"label {a} of {q['id']} is not in the corpus"
                rows.append(f"{q['id']}\t{a}\t1")
        p = OUT / "qrels" / f"{split}.tsv"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n".join(rows) + "\n", encoding="utf-8")
        sums[f"qrels/{split}.tsv"] = hashlib.sha256(p.read_bytes()).hexdigest()
        counts[split] = {"queries": sum(q["split"] == split for q in qs), "relevant_pairs": len(rows) - 1}
    info = {"snapshot": json.loads((SNAP / "manifest.json").read_text())["created"], "documents": len(corpus),
            "splits": counts, "pooled_labels": sum(map(len, extra.values())), "sha256": sums}
    (OUT / "info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    export()
