"""Build the verified test set from the drafts and Nika's verdicts: testset/questions.jsonl.

    uv run python -m legal_ai.qfinalize

Inputs: testset/drafts.jsonl (Claude's drafts) and testset/verdicts.jsonl (a snapshot of the review page's
`qverdicts` store). Only approved or fixed questions are kept; a fix replaces the question/answer text.
Unreviewed drafts are never included. Each question gets a split: one third `dev` (for tuning), two thirds
`test` (final numbers only), stratified by law and type, with a fixed seed so the split never changes.
"""

from __future__ import annotations

import json
import random
from collections import Counter, defaultdict

from .build import ROOT

DRAFTS = ROOT / "testset" / "drafts.jsonl"
VERDICTS = ROOT / "testset" / "verdicts.jsonl"
OUT = ROOT / "testset" / "questions.jsonl"
SEED = 20261125


def _jsonl(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def finalize() -> None:
    drafts = {d["seed_id"]: d for d in _jsonl(DRAFTS) if not d.get("skip")}
    verdicts = {v["id"]: v for v in _jsonl(VERDICTS)}
    kept, counts = [], Counter()
    for sid, d in drafts.items():
        v = verdicts.get(sid)
        counts[v["verdict"] if v else "unreviewed"] += 1
        if not v or v["verdict"] not in ("approve", "fix"):
            continue
        kept.append({
            "id": sid, "kind": d["kind"], "law_id": d["law_id"], "nc_kind": d.get("nc_kind"), "style": d["style"],
            "question": v.get("question") or d["question"], "answer": v.get("answer") or d["answer"],
            "gold": d.get("gold", []), "evidence": d.get("evidence", []), "situation": d["situation"],
            "verdict": v["verdict"], "review_note": v.get("note", ""), "reviewed_at": v["at"],
            "edited": v["verdict"] == "fix" and (v.get("question", d["question"]) != d["question"]
                                                 or v.get("answer", d["answer"]) != d["answer"]),
            "provenance": {"model": d.get("model"), "prompt_sha": d.get("prompt_sha"), "effort": d.get("effort"),
                           "drafted_at": d.get("created_at")},
        })
    # stratified split: within each (kind, law or nc_kind) group, every third question (shuffled) is dev
    groups = defaultdict(list)
    for q in sorted(kept, key=lambda q: q["id"]):
        groups[(q["kind"], q["law_id"] or q["nc_kind"])].append(q)
    rng = random.Random(SEED)
    for g in groups.values():
        rng.shuffle(g)
        for i, q in enumerate(g):
            q["split"] = "dev" if i % 3 == 0 else "test"
    kept.sort(key=lambda q: q["id"])
    OUT.write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in kept), encoding="utf-8")
    print(f"drafts: {dict(counts)}")
    print(f"→ {OUT.name}: {len(kept)} verified questions "
          f"({sum(q['split'] == 'dev' for q in kept)} dev, {sum(q['split'] == 'test' for q in kept)} test)")
    print("by kind:", dict(Counter(q["kind"] for q in kept)))
    print("by law:", dict(Counter(q["law_id"] or "not covered" for q in kept)))


if __name__ == "__main__":
    finalize()
