"""Benchmark of the site's search over Pinecone (web/api/_search.js), on the dev or test questions.

    uv run python -m legal_ai.pinecone_eval [--split dev]

Uses the cached Haiku rewrites (experiments/rewrite/haiku-nothink--<split>.json, no API cost) so runs are
comparable, embeds the questions with the browser model and searches Pinecone
(experiments/apppath/pinecone_eval.mjs). Appends to experiments/pinecone/RESULTS.md.
Stage 1 (2026-11-30) also ran the retired in-browser search on the same questions: same scores (see RESULTS.md).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time

import numpy as np

from . import evalret as E
from .build import ROOT
from .pinecone_sync import api_key

NODE = ROOT / "experiments" / "apppath"
OUT = ROOT / "experiments" / "pinecone"


def run(script: str, pairs: dict, env: dict | None = None) -> dict:
    (NODE / "pc_in.json").write_text(json.dumps(pairs, ensure_ascii=False), encoding="utf-8")
    try:
        subprocess.run(["node", script, "pc_in.json", "pc_out.json"], cwd=NODE, check=True, env=env)
        return json.loads((NODE / "pc_out.json").read_text(encoding="utf-8"))
    finally:
        for f in ("pc_in.json", "pc_out.json"):
            (NODE / f).unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    args = ap.parse_args()
    qs = E.load_questions(args.split)
    cache = json.loads((ROOT / "experiments" / "rewrite" / f"haiku-nothink--{args.split}.json").read_text(encoding="utf-8"))
    pairs = {q["question"]: cache[q["question"]] for q in qs}
    pine = run("pinecone_eval.mjs", pairs, {**os.environ, "PINECONE_API_KEY": api_key()})
    variants = {"pinecone original": pine["original"], "pinecone both_rw2x": pine["both_rw2x"]}
    pooled = {r["id"]: r["extra_gold"] for r in map(json.loads, (ROOT / "testset" / "pooled.jsonl").read_text().splitlines())}
    lines = [f"{args.split} ({len(qs)} questions), cached rewrites",
             "| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |", "|---|---|---|---|---|---|"]
    per = {}
    for name, ranks in variants.items():
        sc = [E.score(ranks[q["question"]], q["gold"]) for q in qs]
        sp = [E.score(ranks[q["question"]], q["gold"] + pooled.get(q["id"], [])) for q in qs]
        per[name] = np.array([s["ndcg@10"] for s in sc])
        m = lambda xs, k: np.mean([x[k] for x in xs])
        lines.append(f"| {name} | {m(sc, 'ndcg@10'):.3f} | {m(sc, 'hit@5'):.3f} | {m(sc, 'recall@20'):.3f} "
                     f"| {m(sp, 'ndcg@10'):.3f} | {m(sp, 'hit@5'):.3f} |")
    report = "\n".join(lines)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "RESULTS.md").open("a", encoding="utf-8") as f:
        f.write(f"\n## Pinecone search ({time.strftime('%Y-%m-%d %H:%M')})\n\n{report}\n")
    print(report)


if __name__ == "__main__":
    main()
