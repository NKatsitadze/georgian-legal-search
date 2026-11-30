"""AI rewrite (option 2): Claude turns an everyday question into the legal wording the articles use, then the
free site search runs on it. Measured with the site's own search code.

    uv run python -m legal_ai.rewrite --split dev [--model claude-haiku-5-5] [--name haiku-nothink]

Uses only this project's key (LEGAL_AI_ANTHROPIC_API_KEY). Rewrites are cached in experiments/rewrite/ so a
re-run costs nothing; the cost of each run is printed from the API's usage numbers.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time

import numpy as np

from . import evalret as E
from .build import ROOT
from .qgen import project_client

DIR = ROOT / "experiments" / "rewrite"
NODE = ROOT / "experiments" / "apppath"
PROMPT = ROOT / "prompts" / "rewrite.md"
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0), "claude-opus-5-5": (4.0, 20.0)}


def rewrite_all(questions: list[str], model: str, cache_path, thinking: bool = False) -> tuple[dict, dict]:
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    client, system = project_client(), PROMPT.read_text(encoding="utf-8")
    usage, times = {"in": 0, "out": 0}, []
    for q in questions:
        if q in cache:
            continue
        t0 = time.time()
        # Thinking off by default: a short rewrite needs no reasoning, and Haiku 5.5 thinks by default (with a
        # 200-token cap, 37 of 85 dev answers were all thinking and no text). Disabling is allowed at effort <= high.
        extra = {} if thinking else {"thinking": {"type": "disabled"}}
        m = client.messages.create(model=model, max_tokens=1024, system=system,
                                   messages=[{"role": "user", "content": q}], **extra)
        if m.stop_reason != "end_turn":
            print(f"warning: stop_reason {m.stop_reason} for: {q[:60]}")
        times.append(time.time() - t0)
        usage["in"] += m.usage.input_tokens
        usage["out"] += m.usage.output_tokens
        cache[q] = "".join(b.text for b in m.content if b.type == "text").strip()
        cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    if times:
        pi, po = PRICES[model]
        usage["usd"] = round((usage["in"] * pi + usage["out"] * po) / 1e6, 5)
        usage["seconds_p50"], usage["seconds_p90"] = float(np.percentile(times, 50)), float(np.percentile(times, 90))
    return cache, usage


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev")
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--name", default="haiku")
    ap.add_argument("--thinking", action="store_true", help="leave the model's default thinking on")
    args = ap.parse_args()
    DIR.mkdir(parents=True, exist_ok=True)
    qs = E.load_questions(args.split)
    texts = [q["question"] for q in qs]
    rewrites, usage = rewrite_all(texts, args.model, DIR / f"{args.name}--{args.split}.json", args.thinking)
    print("API:", usage or "all rewrites cached, no cost")
    pairs = {t: rewrites[t] for t in texts}
    (NODE / "rw_in.json").write_text(json.dumps(pairs, ensure_ascii=False), encoding="utf-8")
    subprocess.run(["node", "rewrite_eval.mjs", "rw_in.json", "rw_out.json"], cwd=NODE, check=True)
    res = json.loads((NODE / "rw_out.json").read_text(encoding="utf-8"))
    for f in ("rw_in.json", "rw_out.json"):
        (NODE / f).unlink()
    pooled = {r["id"]: r["extra_gold"] for r in map(json.loads, (ROOT / "testset" / "pooled.jsonl").read_text().splitlines())}
    lines = [f"rewrite model {args.model}, {args.split} ({len(qs)} questions)",
             "| variant | nDCG@10 | hit@5 | recall@20 | nDCG@10 pooled | hit@5 pooled |", "|---|---|---|---|---|---|"]
    per = {}
    for variant, ranks in res.items():
        sc = [E.score(ranks[q["question"]], q["gold"]) for q in qs]
        sp = [E.score(ranks[q["question"]], q["gold"] + pooled.get(q["id"], [])) for q in qs]
        per[variant] = [s["ndcg@10"] for s in sc]
        m = lambda xs, k: np.mean([x[k] for x in xs])
        lines.append(f"| {variant} | {m(sc, 'ndcg@10'):.3f} | {m(sc, 'hit@5'):.3f} | {m(sc, 'recall@20'):.3f} "
                     f"| {m(sp, 'ndcg@10'):.3f} | {m(sp, 'hit@5'):.3f} |")
    rng = np.random.default_rng(0)
    for v in [k for k in res if k != "original"]:
        d = np.array(per[v]) - np.array(per["original"])
        boot = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
        lines.append(f"{v} − original nDCG@10: {d.mean():+.3f} (95% CI {np.percentile(boot, 2.5):+.3f} … "
                     f"{np.percentile(boot, 97.5):+.3f})")
    report = "\n".join(lines)
    with (DIR / "RESULTS.md").open("a", encoding="utf-8") as f:
        f.write(f"\n## {args.name} on {args.split} ({time.strftime('%Y-%m-%d %H:%M')}), API {usage}\n\n{report}\n")
    print(report)


if __name__ == "__main__":
    main()
