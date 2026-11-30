"""Claude as the reranker (Phase 3, option 1), measured inside a Claude Code session (no API bill).

    uv run python -m legal_ai.llmrerank export --base hybrid-e5-bm25-prefix6 --n 25 --batches 8
    (helper agents write one JSON answer per task into experiments/llmrerank/outputs/)
    uv run python -m legal_ai.llmrerank check experiments/llmrerank/batch_1.txt
    uv run python -m legal_ai.llmrerank score [--name llm-rerank-opus-session-n50]

Each task holds one dev question and the base method's top `n` chunks, in the base method's order, and never
the correct articles. The answer is a ranked list of article IDs (prompts/rerank.md). Scoring puts Claude's
ranking first and the rest of the candidates after it in their original order, then uses the same metrics as
every other method. Note: in this session the reranker is Opus, not the Haiku the app would call, so this is a
best-case estimate of "Claude as reranker".
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from datetime import datetime, timezone

import numpy as np

from . import evalret as E
from . import retrieval as R
from .build import ROOT

DIR = ROOT / "experiments" / "llmrerank"
TASKS, OUTPUTS = DIR / "tasks", DIR / "outputs"
PROMPT = ROOT / "prompts" / "rerank.md"


def safe(qid: str) -> str:
    return qid.replace(":", "__").replace("+", "_plus_")


def export(base: str, n: int, batches: int, split: str) -> None:
    corpus, qs = R.load_corpus(), E.load_questions(split)
    system = E.systems()[base]
    rankings = system.search(corpus, [q["question"] for q in qs])
    for d in (TASKS, OUTPUTS):  # a fresh run: old tasks and answers are removed
        if d.exists():
            shutil.rmtree(d)
    TASKS.mkdir(parents=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    shutil.copy(PROMPT, DIR / "prompt.md")
    # Task names and contents must not reveal the question ID: for one-article questions the ID contains the
    # correct article (a first run leaked it through file names and was discarded). Opaque names, shuffled
    # order; the mapping goes to key.json, which the reranking agents must not open.
    import random
    order = list(range(len(qs)))
    random.Random(7).shuffle(order)
    names, key = [], {}
    for k_task, qi in enumerate(order, 1):
        q, rk = qs[qi], rankings[qi]
        name = f"t{k_task:03d}"
        cands = [corpus[i] for i, _ in rk[:n]]
        lines = [f"Question: {q['question']}", "", "Candidates:"]
        for k, c in enumerate(cands, 1):
            lines.append(f"{k}. [{c['article_id']}] {c['header']}\n{c['text']}")
        task = {"task": name, "candidate_articles": list(dict.fromkeys(c["article_id"] for c in cands)),
                "user_message": "\n\n".join(lines)}
        (TASKS / f"{name}.json").write_text(json.dumps(task, ensure_ascii=False, indent=1), encoding="utf-8")
        names.append(name)
        key[name] = {"id": q["id"], "base": base, "n": n}
    (DIR / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    for b in range(batches):
        (DIR / f"batch_{b + 1}.txt").write_text(
            "\n".join(str(TASKS / f"{x}.json") for x in names[b::batches]) + "\n", encoding="utf-8")
    print(f"{len(names)} tasks ({split}, top {n} of {base}) in {TASKS.relative_to(ROOT)}; {batches} batches")


def _problems(task: dict, out) -> list[str]:
    if not isinstance(out, dict) or set(out) != {"ranked"} or not isinstance(out["ranked"], list):
        return ['answer must be exactly {"ranked": [...]}']
    errs = []
    if len(out["ranked"]) > 10:
        errs.append("more than 10 IDs")
    if len(set(out["ranked"])) != len(out["ranked"]):
        errs.append("an ID is listed twice")
    unknown = [a for a in out["ranked"] if a not in task["candidate_articles"]]
    if unknown:
        errs.append(f"IDs not among the candidates: {unknown}")
    return errs


def check(batch: str) -> None:
    ok, paths = 0, [l.strip() for l in open(batch, encoding="utf-8") if l.strip()]
    for tp in paths:
        task = json.loads(open(tp, encoding="utf-8").read())
        op = OUTPUTS / tp.rsplit("/", 1)[-1]
        if not op.exists():
            print(f"MISSING {op.name}")
            continue
        try:
            errs = _problems(task, json.loads(op.read_text(encoding="utf-8")))
        except json.JSONDecodeError as e:
            errs = [f"invalid JSON: {e}"]
        if errs:
            print(f"FIX {op.name}: {errs}")
        else:
            ok += 1
    print(f"{ok} of {len(paths)} answers pass")


def score(split: str, name: str = "llm-rerank-opus-session", model: str = "Opus") -> None:
    qs = {q["id"]: q for q in E.load_questions(split)}
    per, missing = [], []
    base, n = None, None
    key = json.loads((DIR / "key.json").read_text(encoding="utf-8"))
    for tp in sorted(TASKS.glob("*.json")):
        task = json.loads(tp.read_text(encoding="utf-8"))
        task |= key[task["task"]]
        base, n = task["base"], task.get("n", 25)
        op = OUTPUTS / tp.name
        if not op.exists() or _problems(task, out := json.loads(op.read_text(encoding="utf-8"))):
            missing.append(tp.name)
            continue
        ranked = out["ranked"] + [a for a in task["candidate_articles"] if a not in out["ranked"]]
        q = qs[task["id"]]
        per.append({"id": q["id"], "kind": q["kind"], "law_id": q["law_id"], "gold": q["gold"], "top": ranked[:20],
                    "llm_kept": len(out["ranked"]), **E.score(ranked, q["gold"])})
    if missing:
        print(f"not scored (missing or invalid): {missing}")
    summary = {m: float(np.mean([p[m] for p in per])) for m in E.METRICS}
    entry = {"system": name, "description": f"Claude {model} (Claude Code session) reranking top-{n} of {base}; "
             f"prompt {PROMPT.name}", "split": split, "questions": len(per),
             "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "seconds": None,
             "metrics": summary, "ci95": {m: E.bootstrap([p[m] for p in per]) for m in E.METRICS}}
    E.RUNS.mkdir(parents=True, exist_ok=True)
    (E.RUNS / f"{name}--{split}.json").write_text(json.dumps({**entry, "per_question": per}, ensure_ascii=False,
                                                             indent=1), encoding="utf-8")
    with E.LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    arch = DIR / "archive" / f"{name}--{split}"  # keep the answers: the next export clears outputs/
    if arch.exists():
        shutil.rmtree(arch)
    shutil.copytree(OUTPUTS, arch / "outputs")
    shutil.copy(DIR / "key.json", arch / "key.json")
    E.table()
    print(f"{name:32s} " + "  ".join(f"{m} {summary[m]:.3f}" for m in E.METRICS) + f"   ({len(per)} questions)")
    print(f"articles kept per question: median {np.median([p['llm_kept'] for p in per])}, "
          f"none kept: {sum(p['llm_kept'] == 0 for p in per)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("--base", default="hybrid-e5-bm25-prefix6")
    e.add_argument("--n", type=int, default=25)
    e.add_argument("--batches", type=int, default=8)
    e.add_argument("--split", default="dev")
    c = sub.add_parser("check")
    c.add_argument("batch")
    s = sub.add_parser("score")
    s.add_argument("--split", default="dev")
    s.add_argument("--name", default="llm-rerank-opus-session")
    s.add_argument("--model", default="Opus")
    args = ap.parse_args()
    if args.cmd == "export":
        export(args.base, args.n, args.batches, args.split)
    elif args.cmd == "check":
        check(args.batch)
    else:
        score(args.split, args.name, args.model)


if __name__ == "__main__":
    main()
