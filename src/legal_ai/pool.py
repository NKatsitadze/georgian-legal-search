"""Pooled labels (Phase 3): find correct articles our labels missed.

    uv run python -m legal_ai.pool export      # pool the results of several systems -> judge tasks
    (helper agents write one JSON answer per task into experiments/pool/outputs/)
    uv run python -m legal_ai.pool check experiments/pool/batch_1.txt
    uv run python -m legal_ai.pool review      # Claude's "yes" -> review/pool.json for Nika
    uv run python -m legal_ai.pool apply       # Nika's verdicts (testset/pool_verdicts.jsonl) -> testset/pooled.jsonl
    uv run python -m legal_ai.pool rescore     # all runs re-scored with original + pooled labels

Why: each question was written from one or a few articles, but another article may answer it just as well. A
system that finds such an article is wrongly counted as missing. Pooling (as in TREC) takes the top results of
several different systems, has them judged, and adds the correct ones to the labels.

Who decides: Claude pre-judges every pooled article; only the ones Claude calls "yes" go to Nika ("partly"
means the question can be answered without the article, so it is recorded but not labelled), and only Nika's
approvals become labels. Unreviewed judgments never change the benchmark.
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
from collections import defaultdict

import numpy as np

from . import evalret as E
from .build import ROOT

DIR = ROOT / "experiments" / "pool"
TASKS, OUTPUTS = DIR / "tasks", DIR / "outputs"
PROMPT = ROOT / "prompts" / "pool_judge.md"
REVIEW = ROOT / "review" / "pool.json"
VERDICTS = ROOT / "testset" / "pool_verdicts.jsonl"
POOLED = ROOT / "testset" / "pooled.jsonl"
SNAP = ROOT / "benchmark" / "snapshot"
# Pool sources: (run, depth, LLM-kept only). For the LLM rerankers only the articles the LLM itself chose count
# (the rest of their ranking is first-stage filler); a cross-encoder adds a non-LLM view so the pool does not
# favour the LLM systems. Top-5 of five systems was 2,580 articles, too many to judge well.
SOURCES = [("llm-rerank-haiku-session-n50", 10, True), ("llm-rerank-opus-session-n50", 10, True),
           ("rerank-hybrid-bge-m3-bm25-prefix6", 3, False)]
MAX_CHARS = 4000  # article text shown to the judge and on the review page (long articles are cut, with a note)


def _jsonl(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def article_texts() -> dict[str, dict]:
    """Current text of each article (chunks without future versions), with its header."""
    arts: dict[str, dict] = {}
    future: dict[str, dict] = {}  # articles that exist only as a future version (not yet in force)
    for c in _jsonl(SNAP / "chunks.jsonl"):
        target = future if "~pending" in c["chunk_id"] else arts
        a = target.setdefault(c["article_id"], {"header": c["header"], "parts": []})
        a["parts"].append(c["text"])
    for k, v in future.items():
        if k not in arts:
            arts[k] = {"header": v["header"], "parts": ["[NOT YET IN FORCE: future version]"] + v["parts"]}
    return {k: {"header": v["header"], "text": "\n".join(v["parts"])} for k, v in arts.items()}


def _cut(a: dict) -> dict:
    t = a["text"]
    return {**a, "text": t if len(t) <= MAX_CHARS else t[:MAX_CHARS] + "\n[... article continues]"}


def _show(aid: str, arts: dict) -> str:
    a = arts[aid]
    text = a["text"] if len(a["text"]) <= MAX_CHARS else a["text"][:MAX_CHARS] + "\n[... article continues]"
    return f"[{aid}] {a['header']}\n{text}"


def pool() -> dict[str, list[str]]:
    """question id -> unlabeled articles returned by any pool source (dev and test)."""
    qs = {q["id"]: q for q in E.load_questions("all")}
    found: dict[str, list[str]] = defaultdict(list)
    for name, depth, kept_only in SOURCES:
        for split in ("dev", "test"):
            p = E.RUNS / f"{name}--{split}.json"
            if not p.exists():
                continue
            for r in json.loads(p.read_text(encoding="utf-8"))["per_question"]:
                k = min(depth, r["llm_kept"]) if kept_only else depth
                for a in r["top"][:k]:
                    if a not in qs[r["id"]]["gold"] and a not in found[r["id"]]:
                        found[r["id"]].append(a)
    return dict(found)


def export(batches: int) -> None:
    qs = {q["id"]: q for q in E.load_questions("all")}
    arts, found = article_texts(), pool()
    for d in (TASKS, OUTPUTS):
        if d.exists():
            shutil.rmtree(d)
    TASKS.mkdir(parents=True)
    OUTPUTS.mkdir(parents=True)
    shutil.copy(PROMPT, DIR / "prompt.md")
    order = sorted(found)
    random.Random(11).shuffle(order)
    key, names = {}, []
    for k, qid in enumerate(order, 1):
        q, name = qs[qid], f"p{k:03d}"
        msg = [f"Question: {q['question']}", "", "Articles already marked as answering it:"]
        msg += [_show(a, arts) for a in q["gold"]]
        msg += ["", "Articles to judge:"] + [_show(a, arts) for a in found[qid]]
        task = {"task": name, "articles_to_judge": found[qid], "user_message": "\n\n".join(msg)}
        (TASKS / f"{name}.json").write_text(json.dumps(task, ensure_ascii=False, indent=1), encoding="utf-8")
        key[name], names = qid, names + [name]
    (DIR / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    for b in range(batches):
        (DIR / f"batch_{b + 1}.txt").write_text(
            "\n".join(str(TASKS / f"{x}.json") for x in names[b::batches]) + "\n", encoding="utf-8")
    n = sum(len(v) for v in found.values())
    print(f"{len(names)} questions, {n} unlabeled articles from {len(SOURCES)} sources; "
          f"{batches} batches in {DIR.relative_to(ROOT)}")


def _problems(task: dict, out) -> list[str]:
    if not isinstance(out, dict) or set(out) != {"judgments"} or not isinstance(out["judgments"], list):
        return ['answer must be exactly {"judgments": [...]}']
    errs, seen = [], []
    for j in out["judgments"]:
        if not isinstance(j, dict) or set(j) != {"article", "verdict", "reason"}:
            errs.append(f"each judgment needs exactly article, verdict, reason: {j}")
            continue
        if j["verdict"] not in ("yes", "partly", "no"):
            errs.append(f"verdict must be yes, partly or no: {j['article']}")
        seen.append(j["article"])
    if sorted(seen) != sorted(task["articles_to_judge"]):
        errs.append(f"judge every article in articles_to_judge exactly once (expected {task['articles_to_judge']})")
    return errs


def check(batch: str) -> None:
    ok, paths = 0, [x.strip() for x in open(batch, encoding="utf-8") if x.strip()]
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
        print(f"FIX {op.name}: {errs}") if errs else None
        ok += not errs
    print(f"{ok} of {len(paths)} answers pass")


def review() -> None:
    """Items for Nika: every article Claude judged "yes", with the question and its current labels."""
    qs = {q["id"]: q for q in E.load_questions("all")}
    key, arts = json.loads((DIR / "key.json").read_text(encoding="utf-8")), article_texts()
    items, partly, counts = [], [], defaultdict(int)
    for tp in sorted(TASKS.glob("*.json")):
        task = json.loads(tp.read_text(encoding="utf-8"))
        out = json.loads((OUTPUTS / tp.name).read_text(encoding="utf-8"))
        if _problems(task, out):
            raise SystemExit(f"{tp.name} does not pass the check")
        q = qs[key[task["task"]]]
        for j in out["judgments"]:
            counts[j["verdict"]] += 1
            if j["verdict"] != "yes":  # "partly" = answerable without it: recorded, not sent for labelling
                if j["verdict"] == "partly":
                    partly.append({"question_id": q["id"], "article": j["article"], "reason": j["reason"]})
                continue
            items.append({"id": f"{q['id']}~{j['article']}", "law_id": q["law_id"], "question": q["question"],
                          "answer": q["answer"],
                          "split": q["split"], "gold": [{"id": a, **_cut(arts[a])} for a in q["gold"]],
                          "candidate": {"id": j["article"], **_cut(arts[j["article"]])},
                          "claude": j["verdict"], "reason": j["reason"]})
    REVIEW.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    (DIR / "partly.json").write_text(json.dumps(partly, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Claude's judgments: {dict(counts)}; {len(items)} 'yes' items for Nika in {REVIEW.relative_to(ROOT)}; "
          f"{len(partly)} 'partly' recorded in experiments/pool/partly.json")


def apply() -> None:
    """Nika's approvals -> testset/pooled.jsonl (question id -> extra correct articles)."""
    extra = defaultdict(list)
    for v in _jsonl(VERDICTS):
        if v["verdict"] == "approve":
            qid, aid = v["id"].split("~")  # "~": the page's database allows only A-Z a-z 0-9 _ - . ~ : @ + in IDs
            extra[qid].append(aid)
    POOLED.write_text("".join(json.dumps({"id": k, "extra_gold": sorted(v)}, ensure_ascii=False) + "\n"
                              for k, v in sorted(extra.items())), encoding="utf-8")
    print(f"{sum(map(len, extra.values()))} extra correct articles for {len(extra)} questions -> "
          f"{POOLED.relative_to(ROOT)}")


def rescore() -> None:
    """Re-score every run with original + pooled labels from its stored top-20 lists -> experiments/RESULTS-pooled.md."""
    extra = {r["id"]: r["extra_gold"] for r in _jsonl(POOLED)} if POOLED.exists() else {}
    rows = []
    for p in sorted(E.RUNS.glob("*.json")):
        run = json.loads(p.read_text(encoding="utf-8"))
        per = [E.score(r["top"], r["gold"] + extra.get(r["id"], [])) for r in run["per_question"]]
        rows.append((run["split"], run["system"], len(per), {m: float(np.mean([x[m] for x in per])) for m in E.METRICS}))
    lines = ["# Results with pooled labels", "",
             f"Same runs as RESULTS.md, re-scored with {sum(map(len, extra.values()))} extra correct articles "
             f"approved by Nika (testset/pooled.jsonl).", ""]
    for split in ("test", "dev"):
        lines += [f"## {split}", "", "| system | questions | " + " | ".join(E.METRICS) + " |",
                  "|---|---|" + "---|" * len(E.METRICS)]
        for s, name, n, m in sorted((r for r in rows if r[0] == split), key=lambda r: -r[3]["ndcg@10"]):
            lines.append(f"| {name} | {n} | " + " | ".join(f"{m[k]:.3f}" for k in E.METRICS) + " |")
        lines.append("")
    (ROOT / "experiments" / "RESULTS-pooled.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("--batches", type=int, default=10)
    c = sub.add_parser("check")
    c.add_argument("batch")
    for name in ("review", "apply", "rescore"):
        sub.add_parser(name)
    args = ap.parse_args()
    if args.cmd == "export":
        export(args.batches)
    elif args.cmd == "check":
        check(args.batch)
    else:
        {"review": review, "apply": apply, "rescore": rescore}[args.cmd]()


if __name__ == "__main__":
    main()
