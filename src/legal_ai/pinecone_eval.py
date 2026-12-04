"""Benchmark of the site's search over Pinecone (web/api/_search.js), on the dev or test questions.

    uv run python -m legal_ai.pinecone_eval [--split dev]
    uv run python -m legal_ai.pinecone_eval --rerank haiku-nothink [--thinking disabled|adaptive] [--split dev]

Uses the cached Haiku rewrites (experiments/rewrite/haiku-nothink--<split>.json, no API cost) so runs are
comparable, embeds the questions with the browser model and searches Pinecone
(experiments/apppath/pinecone_eval.mjs). Appends to experiments/pinecone/RESULTS.md.
--rerank: stage 3, Claude Haiku reranks the top 50 chunks (experiments/apppath/rerank_eval.mjs). Haiku's answers
are cached in experiments/pinecone/rerank-<name>--<split>.json (re-scoring is free), and the result is compared
with the same search without reranking, with a paired bootstrap CI on nDCG@10.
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
from .rewrite import PRICES

KEY_VAR = "LEGAL_AI_ANTHROPIC_API_KEY"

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


def project_key() -> str:
    """LEGAL_AI_ANTHROPIC_API_KEY only (never the global ANTHROPIC_API_KEY), from the environment or .env."""
    key = os.environ.get(KEY_VAR)
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == KEY_VAR:
                key = value.strip().strip("'\"")
    if not key:
        raise SystemExit(f"No {KEY_VAR} in .env")
    return key


def table(qs: list[dict], variants: dict, title: str) -> tuple[list[str], dict]:
    pooled = {r["id"]: r["extra_gold"] for r in map(json.loads, (ROOT / "testset" / "pooled.jsonl").read_text().splitlines())}
    lines = [title, "| search | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |", "|---|---|---|---|---|---|"]
    per = {}
    for name, ranks in variants.items():
        sc = [E.score(ranks[q["question"]], q["gold"]) for q in qs]
        sp = [E.score(ranks[q["question"]], q["gold"] + pooled.get(q["id"], [])) for q in qs]
        per[name] = np.array([s["ndcg@10"] for s in sc])
        m = lambda xs, k: np.mean([x[k] for x in xs])
        lines.append(f"| {name} | {m(sc, 'ndcg@10'):.3f} | {m(sc, 'hit@5'):.3f} | {m(sc, 'recall@20'):.3f} "
                     f"| {m(sp, 'ndcg@10'):.3f} | {m(sp, 'hit@5'):.3f} |")
    return lines, per


def rerank_main(args, qs, pairs) -> None:
    cache = OUT / f"rerank-{args.rerank}--{args.split}.json"
    OUT.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PINECONE_API_KEY": api_key(), KEY_VAR: project_key()}
    (NODE / "pc_in.json").write_text(json.dumps(pairs, ensure_ascii=False), encoding="utf-8")
    try:
        subprocess.run(["node", "rerank_eval.mjs", "pc_in.json", "pc_out.json", str(cache), args.thinking],
                       cwd=NODE, check=True, env=env)
        res = json.loads((NODE / "pc_out.json").read_text(encoding="utf-8"))
    finally:
        for f in ("pc_in.json", "pc_out.json"):
            (NODE / f).unlink(missing_ok=True)
    lines, per = table(qs, {"no rerank": res["baseline"], f"rerank {args.rerank}": res["rerank"]},
                       f"{args.split} ({len(qs)} questions), cached rewrites, Haiku thinking {args.thinking}")
    d = per[f"rerank {args.rerank}"] - per["no rerank"]
    rng = np.random.default_rng(0)
    boot = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    info = res["info"].values()
    errors = [i["error"] for i in info if i["error"]]
    ms = sorted(i["ms"] for i in info if i["ms"] is not None)
    u = [i["usage"] for i in info if i["usage"]]
    tin, tout = sum(x["input_tokens"] for x in u), sum(x["output_tokens"] for x in u)
    pin, pout = PRICES["claude-haiku-5-5"]
    lines += [f"rerank − no rerank nDCG@10: {d.mean():+.3f} (95% CI {np.percentile(boot, 2.5):+.3f} … "
              f"{np.percentile(boot, 97.5):+.3f}); better on {int((d > 0).sum())}, worse on {int((d < 0).sum())}",
              f"Haiku failures: {len(errors)} {sorted(set(errors))}; latency p50 {ms[len(ms) // 2] / 1000:.1f} s, "
              f"p90 {ms[int(len(ms) * 0.9)] / 1000:.1f} s; tokens per question {tin / max(len(u), 1):,.0f} in / "
              f"{tout / max(len(u), 1):,.0f} out = ${(tin * pin + tout * pout) / 1e6 / max(len(u), 1):.4f} per question"]
    report = "\n".join(lines)
    with (OUT / "RESULTS.md").open("a", encoding="utf-8") as f:
        f.write(f"\n## Stage 3: Haiku rerank, {args.rerank} ({time.strftime('%Y-%m-%d %H:%M')})\n\n{report}\n")
    print(report)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--rewrites", default="haiku-nothink", help="cached rewrites: experiments/rewrite/<name>--<split>.json")
    ap.add_argument("--rerank", help="name of a stage-3 rerank run")
    ap.add_argument("--thinking", default="disabled", choices=["disabled", "adaptive"])
    args = ap.parse_args()
    qs = E.load_questions(args.split)
    cache_path = ROOT / "experiments" / "rewrite" / f"{args.rewrites}--{args.split}.json"
    # Without cached rewrites (making them is a paid Claude call) only the original question is searched.
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else None
    pairs = {q["question"]: cache[q["question"]] if cache else q["question"] for q in qs}
    if args.rerank:
        return rerank_main(args, qs, pairs)
    pine = run("pinecone_eval.mjs", pairs, {**os.environ, "PINECONE_API_KEY": api_key()})
    variants = {"pinecone original": pine["original"]}
    if cache:
        variants["pinecone both_rw2x"] = pine["both_rw2x"]
    pooled = {r["id"]: r["extra_gold"] for r in map(json.loads, (ROOT / "testset" / "pooled.jsonl").read_text().splitlines())}
    lines = [f"{args.split} ({len(qs)} questions), " + (f"cached rewrites {args.rewrites}" if cache else "no rewrites (original question only)"),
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
