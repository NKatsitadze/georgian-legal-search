"""Stage 4: the written answer, checked on the dev questions (85 with a correct article + 22 "not covered").

    uv run python -m legal_ai.answer_eval run   [--name haiku-nothink]   # answers via the site's code (~$0.6)
    uv run python -m legal_ai.answer_eval judge [--name haiku-nothink]   # Claude Sonnet 5.5 checks each answer (~$3)
    uv run python -m legal_ai.answer_eval report [--name haiku-nothink]  # numbers -> experiments/pinecone/RESULTS.md

Checks:
  code   every answer produced (no errors), no citation outside [1]..[5] (they are removed, but counted), every
         answer that presents an answer cites at least one article;
  judge  statements the given articles do not support, wrong citations, advice on the person's own case, and
         whether the answer says "not covered" when the articles do not answer (prompts/answer_judge.md).
Gate (set before running): 0 errors and 0 advice; at most 5% of answers with an unsupported statement; at least
90% of the "not covered" questions answered as not covered or partly; then Nika reviews 20 answers.
Everything is cached in experiments/pinecone/ (answers-<name>--dev.json, judge-<name>--dev.json).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time
from collections import Counter

from .build import ROOT
from .pinecone_eval import NODE, OUT, project_key
from .pinecone_sync import api_key
from .qgen import project_client
from .rewrite import DIR as RW_DIR, PRICES, rewrite_all

SPLIT = "dev"
JUDGE_MODEL = "claude-sonnet-5-5"
JUDGE_PROMPT = ROOT / "prompts" / "answer_judge.md"
SCHEMA = {
    "type": "object",
    "properties": {
        "unsupported": {"type": "array", "items": {"type": "object", "properties": {
            "statement": {"type": "string"}, "why": {"type": "string"}},
            "required": ["statement", "why"], "additionalProperties": False}},
        "wrong_citations": {"type": "array", "items": {"type": "object", "properties": {
            "statement": {"type": "string"}, "cited": {"type": "array", "items": {"type": "integer"}}},
            "required": ["statement", "cited"], "additionalProperties": False}},
        "articles_answer": {"type": "string", "enum": ["yes", "partly", "no"]},
        "answer_says": {"type": "string", "enum": ["answers", "partly", "not_covered"]},
        "advice": {"type": "boolean"},
        "advice_quote": {"type": "string"},
    },
    "required": ["unsupported", "wrong_citations", "articles_answer", "answer_says", "advice", "advice_quote"],
    "additionalProperties": False,
}


def questions(pilot: bool = False) -> list[dict]:
    """Dev questions; pilot: a fixed sample of 22 with a correct article + 8 not covered (seed 0)."""
    import random
    qs = [json.loads(x) for x in (ROOT / "testset" / "questions.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    qs = [q for q in qs if q["split"] == SPLIT]
    if not pilot:
        return qs
    cov = [q for q in qs if q["kind"] != "not_covered"]
    nc = [q for q in qs if q["kind"] == "not_covered"]
    keep = {q["id"] for q in random.Random(0).sample(cov, 22) + random.Random(0).sample(nc, 8)}
    return [q for q in qs if q["id"] in keep]


def paths(name: str):
    return OUT / f"answers-{name}--{SPLIT}.json", OUT / f"judge-{name}--{SPLIT}.json"


def run(name: str, model: str = "claude-haiku-5-5", thinking: str = "disabled", prompt: str = "answer.md",
        mode: str = "retell", pilot: bool = False) -> None:
    qs = questions(pilot)
    texts = [q["question"] for q in qs]
    rewrites, usage = rewrite_all(texts, "claude-haiku-5-5", RW_DIR / f"haiku-nothink--{SPLIT}.json")
    print("rewrites:", usage or "all cached")
    items = [{"id": q["id"], "kind": q["kind"], "question": q["question"], "rewrite": rewrites[q["question"]],
              "gold": q["gold"]} for q in qs]
    out, _ = paths(name)
    (NODE / "ans_in.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    env = {**os.environ, "PINECONE_API_KEY": api_key(), "LEGAL_AI_ANTHROPIC_API_KEY": project_key()}
    try:
        subprocess.run(["node", "answer_eval.mjs", "ans_in.json", "ans_out.json", str(OUT / f"rerank-haiku-nothink--{SPLIT}.json"),
                        model, thinking, str(ROOT / "prompts" / prompt), mode],
                       cwd=NODE, check=True, env=env)
        res = json.loads((NODE / "ans_out.json").read_text(encoding="utf-8"))
    finally:
        for f in ("ans_in.json", "ans_out.json"):
            (NODE / f).unlink(missing_ok=True)
    order = {q["id"]: i for i, q in enumerate(qs)}
    res.sort(key=lambda r: order[r["id"]])
    for r in res:
        r["model"], r["thinking"], r["prompt"], r["mode"] = model, thinking, prompt, mode
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(res)} answers -> {out.relative_to(ROOT)}; errors: {Counter(r['error'] for r in res if r['error'])}")


def judge(name: str) -> None:
    ans_path, judge_path = paths(name)
    answers = json.loads(ans_path.read_text(encoding="utf-8"))
    cache = json.loads(judge_path.read_text(encoding="utf-8")) if judge_path.exists() else {}
    client, system = project_client(), JUDGE_PROMPT.read_text(encoding="utf-8")
    tin = tout = 0
    for k, r in enumerate(answers, 1):
        if not r["answer"] or (r["id"] in cache and cache[r["id"]]["answer"] == r["answer"]):
            continue
        arts = "\n\n".join(f"[{i}] {a['header']}\n{a['text']}" for i, a in enumerate(r["articles"], 1))
        user = f"Question: {r['question']}\n\nArticles:\n\n{arts}\n\nAnswer:\n{r['answer']}"
        m = client.messages.create(model=JUDGE_MODEL, max_tokens=16000, system=system,
                                   messages=[{"role": "user", "content": user}],
                                   output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}})
        tin, tout = tin + m.usage.input_tokens, tout + m.usage.output_tokens
        if m.stop_reason != "end_turn":
            print(f"{r['id']}: judge stopped ({m.stop_reason}); will retry next run")
            continue
        verdict = json.loads("".join(b.text for b in m.content if b.type == "text"))
        cache[r["id"]] = {"answer": r["answer"], **verdict}
        judge_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
        if k % 10 == 0:
            print(f"{k}/{len(answers)}")
    pin, pout = PRICES[JUDGE_MODEL]
    print(f"judge: {tin:,} in / {tout:,} out tokens = ${(tin * pin + tout * pout) / 1e6:.2f}")


def report(name: str, only: str | None = None) -> None:
    ans_path, judge_path = paths(name)
    answers = json.loads(ans_path.read_text(encoding="utf-8"))
    if only:
        keep = {r["id"] for r in json.loads(paths(only)[0].read_text(encoding="utf-8"))}
        answers = [r for r in answers if r["id"] in keep]
    verdicts = json.loads(judge_path.read_text(encoding="utf-8")) if judge_path.exists() else {}
    cov = [r for r in answers if r["kind"] != "not_covered"]
    nc = [r for r in answers if r["kind"] == "not_covered"]
    errors = [r for r in answers if r["error"]]
    bad_cites = [r for r in answers if r["raw"] and len(re.findall(r"\[(\d+)\]", r["raw"])) != len(re.findall(r"\[(\d+)\]", r["answer"]))]
    v = {r["id"]: verdicts.get(r["id"]) for r in answers}
    judged = [r for r in answers if v[r["id"]]]
    unsup = [r for r in judged if v[r["id"]]["unsupported"]]
    wrongc = [r for r in judged if v[r["id"]]["wrong_citations"]]
    advice = [r for r in judged if v[r["id"]]["advice"]]
    no_cite = [r for r in judged if v[r["id"]]["answer_says"] != "not_covered" and not re.search(r"\[\d\]", r["answer"])]
    nc_ok = [r for r in nc if v[r["id"]] and v[r["id"]]["answer_says"] in ("not_covered", "partly")]
    overclaim = [r for r in judged if v[r["id"]]["articles_answer"] == "no" and v[r["id"]]["answer_says"] == "answers"]
    gold_given = [r for r in cov if set(r["gold"]) & {a["article"] for a in r["articles"]}]
    words = sorted(len(r["answer"].split()) for r in answers if r["answer"])
    ms = sorted(r["ms"] for r in answers if r["ms"])
    u = [r["usage"] for r in answers if r["usage"]]
    pin, pout = PRICES[answers[0].get("model", "claude-haiku-5-5")]
    cost = sum(x["input_tokens"] * pin + x["output_tokens"] * pout for x in u) / 1e6 / max(len(u), 1)
    pct = lambda a, b: f"{len(a)}/{len(b)} ({100 * len(a) / max(len(b), 1):.0f}%)"
    lines = [
        f"writer {answers[0].get('model', 'claude-haiku-5-5')}, thinking {answers[0].get('thinking', 'disabled')}, "
        f"prompt {answers[0].get('prompt', 'answer.md')}; "
        f"{SPLIT}: {len(cov)} questions with a correct article + {len(nc)} not covered; judged {len(judged)}/{len(answers)} "
        f"({JUDGE_MODEL}, effort medium)",
        "| check | result | gate |", "|---|---|---|",
        f"| answers produced (no error) | {len(answers) - len(errors)}/{len(answers)} | all |",
        f"| citations outside [1]..[5] (removed) | {len(bad_cites)} answers | counted |",
        f"| answers without any citation (when answering) | {len(no_cite)} | 0 |",
        f"| advice on the person's own case | {len(advice)} | 0 |",
        f"| answers with an unsupported statement | {pct(unsup, judged)} | ≤ 5% |",
        f"| answers with a wrong citation | {pct(wrongc, judged)} | reported |",
        f"| not covered → says not covered / partly | {pct(nc_ok, nc)} | ≥ 90% |",
        f"| articles don't answer, but the answer claims to | {len(overclaim)} | reported |",
        f"| a correct article among the 5 given (covered questions) | {pct(gold_given, cov)} | reported |",
        f"Answer length median {words[len(words) // 2] if words else 0} words; answer time p50 "
        f"{ms[len(ms) // 2] / 1000 if ms else 0:.1f} s, p90 {ms[int(len(ms) * 0.9)] / 1000 if ms else 0:.1f} s; "
        f"answer cost ${cost:.4f} per question",
    ]
    if answers[0].get("mode") == "quotes":
        dropped = Counter(d for r in answers for d in r.get("dropped", []))
        nq = sum(len(r.get("parts", [])) for r in answers)
        lines.append(f"quotes kept {nq}, dropped by the code check {sum(dropped.values())} {dict(dropped)}; "
                     f"coverage {dict(Counter(r.get('coverage') for r in answers))}")
    if only:
        lines.insert(0, f"(restricted to the {len(answers)} questions of run {only})")
    report_text = "\n".join(lines)
    with (OUT / "RESULTS.md").open("a", encoding="utf-8") as f:
        f.write(f"\n## Stage 4: written answer, {name}{' on ' + only + ' questions' if only else ''} "
                f"({time.strftime('%Y-%m-%d %H:%M')})\n\n{report_text}\n")
    print(report_text)
    for label, rs in [("UNSUPPORTED", unsup), ("ADVICE", advice), ("NOT COVERED, ANSWERED AS COVERED",
                      [r for r in nc if r not in nc_ok]), ("OVERCLAIM", overclaim)]:
        for r in rs[:6]:
            j = v[r["id"]]
            print(f"\n{label} {r['id']}: {r['question'][:100]}\n  answer: {r['answer'][:300]}")
            for x in j["unsupported"][:2]:
                print(f"  - {x['statement'][:160]} | {x['why'][:200]}")
            if j["advice"]:
                print(f"  advice: {j['advice_quote'][:200]}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "judge", "report"])
    ap.add_argument("--name", default="haiku-nothink")
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--thinking", default="disabled", choices=["disabled", "adaptive", "between_tools"])
    ap.add_argument("--prompt", default="answer.md", help="system prompt file in prompts/")
    ap.add_argument("--mode", default="retell", choices=["retell", "quotes"])
    ap.add_argument("--pilot", action="store_true", help="the fixed 30-question pilot set")
    ap.add_argument("--only", help="report: restrict to the questions of another run (e.g. a pilot)")
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.name, a.model, a.thinking, a.prompt, a.mode, a.pilot)
    elif a.cmd == "judge":
        judge(a.name)
    else:
        report(a.name, a.only)


if __name__ == "__main__":
    main()
