"""Measure search methods on the verified test questions (Phase 3).

    uv run python -m legal_ai.evalret run e5 bm25-plain --split dev
    uv run python -m legal_ai.evalret compare e5 bm25-plain --split dev
    uv run python -m legal_ai.evalret table

Scoring is per article: a correct article counts as found if any of its chunks is retrieved. Only answerable
questions are scored ("not covered" ones have no correct article; they are for Phase 4). Choices are made on
`dev`; `test` is scored once at the end. Every run is kept in experiments/runs/ and logged in
experiments/results.jsonl (failures too); experiments/RESULTS.md is rebuilt from the log.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from datetime import datetime, timezone

import numpy as np

from .build import ROOT
from . import retrieval as R

QUESTIONS = ROOT / "testset" / "questions.jsonl"
# 30 questions for the 10 laws added after the benchmark (2026-12-04): not part of the frozen benchmark
NEW_LAWS_QUESTIONS = QUESTIONS.parent / "new-laws.jsonl"
EXP = ROOT / "experiments"
RUNS, LOG, TABLE = EXP / "runs", EXP / "results.jsonl", EXP / "RESULTS.md"
METRICS = ["hit@5", "recall@5", "recall@20", "ndcg@10", "mrr@10"]
E5 = "nkatsitadze/georgian-e5-small"


def systems() -> dict:
    e5, m3 = R.Dense(E5), R.Dense("BAAI/bge-m3", batch_size=8)
    bm = {m: R.BM25(m) for m in ("plain", "stem", "stem2", "prefix5", "prefix6")}
    s = {
        "e5": e5,
        "e5-prefixes": R.Dense(E5, "query: ", "passage: "),
        "e5-no-header": R.Dense(E5, header=False),
        "bge-m3": m3,
        "bm25-plain": bm["plain"], "bm25-stem": bm["stem"], "bm25-stem2": bm["stem2"], "bm25-prefix5": bm["prefix5"],
        "bm25-prefix6": bm["prefix6"],
    }
    for d in ("e5", "bge-m3"):
        for b in ("plain", "stem", "stem2", "prefix5", "prefix6"):
            s[f"hybrid-{d}-bm25-{b}"] = R.Hybrid(s[d], bm[b])
    for base in list(s):
        s[f"rerank-{base}"] = R.Rerank(s[base])
    return s


def load_questions(split: str) -> list[dict]:
    """split: dev, test, all (the frozen benchmark) or newlaws (testset/new-laws.jsonl)."""
    path = NEW_LAWS_QUESTIONS if split == "newlaws" else QUESTIONS
    qs = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    return [q for q in qs if q["gold"] and (split == "all" or q["split"] == split)]


def article_ranking(corpus, ranking) -> list[str]:
    seen, out = set(), []
    for i, _ in ranking:
        a = corpus[i]["article_id"]
        if a not in seen:
            seen.add(a)
            out.append(a)
    return out


def score(ranked: list[str], gold: list[str]) -> dict:
    g = set(gold)
    rel = [1 if a in g else 0 for a in ranked]
    dcg = sum(r / math.log2(k + 2) for k, r in enumerate(rel[:10]))
    idcg = sum(1 / math.log2(k + 2) for k in range(min(len(g), 10)))
    first = next((k + 1 for k, r in enumerate(rel[:10]) if r), None)
    return {"hit@5": float(any(rel[:5])), "recall@5": sum(rel[:5]) / len(g), "recall@20": sum(rel[:20]) / len(g),
            "ndcg@10": dcg / idcg, "mrr@10": 1 / first if first else 0.0}


def bootstrap(values: list[float], n: int = 2000, seed: int = 0) -> tuple[float, float]:
    rng, arr = random.Random(seed), np.array(values)
    means = [arr[[rng.randrange(len(arr)) for _ in arr]].mean() for _ in range(n)]
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def run(names: list[str], split: str) -> None:
    corpus, qs, all_systems = R.load_corpus(), load_questions(split), systems()
    RUNS.mkdir(parents=True, exist_ok=True)
    for name in names:
        system, t0 = all_systems[name], time.time()
        entry = {"system": name, "description": system.name, "split": split, "questions": len(qs),
                 "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            rankings = system.search(corpus, [q["question"] for q in qs])
        except Exception as e:  # record failures too
            entry |= {"failed": f"{type(e).__name__}: {e}"}
            with LOG.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            print(f"{name}: FAILED {entry['failed']}")
            continue
        per = []
        for q, rk in zip(qs, rankings):
            arts = article_ranking(corpus, rk)
            per.append({"id": q["id"], "kind": q["kind"], "law_id": q["law_id"], "gold": q["gold"],
                        "top": arts[:20], **score(arts, q["gold"])})
        summary = {m: float(np.mean([p[m] for p in per])) for m in METRICS}
        cis = {m: bootstrap([p[m] for p in per]) for m in METRICS}
        entry |= {"seconds": round(time.time() - t0, 1), "metrics": summary, "ci95": cis}
        (RUNS / f"{name}--{split}.json").write_text(json.dumps({**entry, "per_question": per}, ensure_ascii=False,
                                                               indent=1), encoding="utf-8")
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        print(f"{name:32s} " + "  ".join(f"{m} {summary[m]:.3f}" for m in METRICS) + f"   ({entry['seconds']}s)")
    table()


def compare(a: str, b: str, split: str, metric: str = "ndcg@10") -> None:
    ra = json.loads((RUNS / f"{a}--{split}.json").read_text(encoding="utf-8"))["per_question"]
    rb = {p["id"]: p for p in json.loads((RUNS / f"{b}--{split}.json").read_text(encoding="utf-8"))["per_question"]}
    for m in METRICS if metric == "all" else [metric]:
        diffs = [rb[p["id"]][m] - p[m] for p in ra]
        lo, hi = bootstrap(diffs)
        verdict = "b better" if lo > 0 else "a better" if hi < 0 else "no clear difference"
        print(f"{m:10s} {b} − {a} = {np.mean(diffs):+.3f}  (95% CI {lo:+.3f} … {hi:+.3f})  → {verdict}")


def table() -> None:
    if not LOG.exists():
        return
    latest = {}
    for x in LOG.read_text(encoding="utf-8").splitlines():
        e = json.loads(x)
        latest[(e["system"], e["split"])] = e
    lines = ["# Phase 3 results", "", "Rebuilt from `results.jsonl` (latest run of each system). Scores are per "
             "article on answerable questions; 95% bootstrap intervals in brackets. Choices are made on `dev`.", ""]
    for split in ("dev", "test", "all"):
        rows = [e for (s, sp), e in latest.items() if sp == split]
        if not rows:
            continue
        lines += [f"## {split} ({rows[0]['questions']} questions)", "",
                  "| system | " + " | ".join(METRICS) + " | seconds |", "|---|" + "---|" * (len(METRICS) + 1)]
        for e in sorted(rows, key=lambda e: -e.get("metrics", {}).get("ndcg@10", -1)):
            if "failed" in e:
                lines.append(f"| {e['system']} | FAILED: {e['failed'][:80]} |" + " |" * len(METRICS))
                continue
            cells = [f"{e['metrics'][m]:.3f} [{e['ci95'][m][0]:.2f}–{e['ci95'][m][1]:.2f}]" for m in METRICS]
            lines.append(f"| {e['system']} | " + " | ".join(cells) + f" | {e['seconds']} |")
        lines.append("")
    TABLE.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("names", nargs="+")
    r.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    c = sub.add_parser("compare")
    c.add_argument("a")
    c.add_argument("b")
    c.add_argument("--split", default="dev")
    c.add_argument("--metric", default="all")
    sub.add_parser("table")
    args = ap.parse_args()
    if args.cmd == "run":
        run(args.names, args.split)
    elif args.cmd == "compare":
        compare(args.a, args.b, args.split, args.metric)
    else:
        table()


if __name__ == "__main__":
    main()
