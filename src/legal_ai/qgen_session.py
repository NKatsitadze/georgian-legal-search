"""Draft test questions inside a Claude Code session instead of through the API (no API bill).

    uv run python -m legal_ai.qgen_session export --plan full --batches 8
    (helper agents write one JSON answer per task into testset/session/outputs/)
    uv run python -m legal_ai.qgen_session ingest

`export` writes each remaining seed's exact input (the same system prompt and user message the API run
sends) to testset/session/tasks/, plus batch lists. `ingest` validates every answer against the same JSON
schema, runs the same checks (evidence quotes exist in the articles, word overlap) and appends the clean ones
to testset/drafts.jsonl with `via: claude-code-session`. Answers that fail a check are listed for redoing.
"""

from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone

from .build import ROOT
from .qgen import ANSWERABLE_SCHEMA, MODEL, OUT, PROMPTS, finish_answerable, make_ctx, remaining, answerable_request

DIR = ROOT / "testset" / "session"
TASKS, OUTPUTS = DIR / "tasks", DIR / "outputs"


def safe(seed_id: str) -> str:
    return seed_id.replace(":", "__").replace("+", "_plus_")


def export(plan: str, batches: int, include_reserves: bool) -> None:
    ctx = make_ctx()
    seeds, _, _ = remaining(plan, include_reserves=include_reserves)
    done_outputs = {p.stem for p in OUTPUTS.glob("*.json")} if OUTPUTS.exists() else set()
    seeds = [s for s in seeds if safe(s["seed_id"]) not in done_outputs]
    if TASKS.exists():
        shutil.rmtree(TASKS)
    TASKS.mkdir(parents=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    shutil.copy(PROMPTS / "qgen_system.md", DIR / "system_prompt.md")
    (DIR / "schema.json").write_text(json.dumps(ANSWERABLE_SCHEMA, ensure_ascii=False, indent=2), encoding="utf-8")
    for s in seeds:
        (TASKS / f"{safe(s['seed_id'])}.json").write_text(json.dumps(
            {"seed_id": s["seed_id"], "kind": s["kind"], "law_id": s["law_id"], "style": s["style"],
             "article_ids": s["article_ids"], "user_message": answerable_request(s, ctx)},
            ensure_ascii=False, indent=1), encoding="utf-8")
    # batches: keep each law's tasks together, balanced by size
    order = sorted(seeds, key=lambda s: (s["law_id"], s["kind"], s["seed_id"]))
    groups = [order[i::batches] for i in range(batches)]
    for i, g in enumerate(groups, 1):
        (DIR / f"batch_{i}.txt").write_text("\n".join(str(TASKS / f"{safe(s['seed_id'])}.json") for s in g) + "\n",
                                            encoding="utf-8")
    print(f"{len(seeds)} tasks in {TASKS.relative_to(ROOT)}, {batches} batches in {DIR.relative_to(ROOT)}")


def _valid(out: dict) -> list[str]:
    errs = []
    for k in ANSWERABLE_SCHEMA["required"]:
        if k not in out:
            errs.append(f"missing {k}")
    extra = set(out) - set(ANSWERABLE_SCHEMA["properties"])
    if extra:
        errs.append(f"unexpected fields {sorted(extra)}")
    if errs:
        return errs
    if not isinstance(out["skip"], bool):
        errs.append("skip is not true/false")
    for k in ("skip_reason", "situation", "question", "answer"):
        if not isinstance(out[k], str):
            errs.append(f"{k} is not a string")
    if not isinstance(out["evidence"], list) or not all(
            isinstance(e, dict) and set(e) == {"article_id", "quotes"} and isinstance(e["quotes"], list)
            and all(isinstance(q, str) for q in e["quotes"]) for e in out["evidence"]):
        errs.append("evidence has the wrong shape")
    if not out["skip"] and (not out["question"].strip() or not out["answer"].strip() or not out["evidence"]):
        errs.append("empty question, answer or evidence")
    return errs


def ingest() -> None:
    ctx = make_ctx()
    drafted = {json.loads(x)["seed_id"] for x in OUT.read_text(encoding="utf-8").splitlines()}
    added, bad = 0, []
    with OUT.open("a", encoding="utf-8") as f:
        for path in sorted(OUTPUTS.glob("*.json")):
            if path.stem in {safe(s) for s in drafted}:
                continue  # already imported (its task file may be gone after a later export)
            task_path = TASKS / path.name
            if not task_path.exists():
                bad.append((path.name, ["no matching task file"]))
                continue
            task = json.loads(task_path.read_text(encoding="utf-8"))
            if task["seed_id"] in drafted:
                continue
            try:
                out = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                bad.append((path.name, [f"invalid JSON: {e}"]))
                continue
            errs = _valid(out)
            if errs:
                bad.append((path.name, errs))
                continue
            seed = {"seed_id": task["seed_id"], "kind": task["kind"], "law_id": task["law_id"],
                    "style": task["style"], "article_ids": task["article_ids"]}
            rec = {"seed_id": seed["seed_id"], "kind": seed["kind"], "law_id": seed["law_id"], "style": seed["style"],
                   "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "effort": None,
                   **finish_answerable(seed, ctx, out),
                   "model": MODEL, "via": "claude-code-session", "cost_usd": 0.0}
            if rec["problems"]:
                bad.append((path.name, rec["problems"]))
                continue
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            drafted.add(seed["seed_id"])
            added += 1
    print(f"added {added} drafts to {OUT.relative_to(ROOT)}")
    for name, errs in bad:
        print(f"  REDO {name}: {errs}")


def check(batch: str) -> None:
    """Validate the answers for one batch without adding them anywhere (for the drafting agents)."""
    ctx = make_ctx()
    paths = [line.strip() for line in open(batch, encoding="utf-8") if line.strip()]
    ok, missing = 0, 0
    for tp in paths:
        task = json.loads(open(tp, encoding="utf-8").read())
        op = OUTPUTS / (task_name := tp.rsplit("/", 1)[-1])
        if not op.exists():
            missing += 1
            print(f"MISSING {task_name}")
            continue
        try:
            out = json.loads(op.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"FIX {task_name}: invalid JSON: {e}")
            continue
        errs = _valid(out)
        if not errs:
            seed = {k: task[k] for k in ("seed_id", "kind", "law_id", "style", "article_ids")}
            errs = finish_answerable(seed, ctx, out)["problems"]
        if errs:
            print(f"FIX {task_name}: {errs}")
        else:
            ok += 1
    print(f"{ok} of {len(paths)} answers pass" + (f"; {missing} not written yet" if missing else ""))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("--plan", default="full")
    e.add_argument("--batches", type=int, default=8)
    e.add_argument("--reserves", action="store_true", help="also export reserve seeds (to replace skipped ones)")
    sub.add_parser("ingest")
    c = sub.add_parser("check")
    c.add_argument("batch", help="path to a batch_N.txt file")
    args = ap.parse_args()
    if args.cmd == "export":
        export(args.plan, args.batches, args.reserves)
    elif args.cmd == "check":
        check(args.batch)
    else:
        ingest()


if __name__ == "__main__":
    main()
