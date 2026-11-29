"""Draft test questions with Claude (Phase 2). Every draft is reviewed by Nika before it counts.

    uv run python -m legal_ai.qgen --plan pilot          # ~22 questions, ~$2
    uv run python -m legal_ai.qgen --plan full           # the rest (resumes; skips seeds already drafted)

One API call per seed:
  single   one article in force → a question it answers
  multi    a few neighbouring articles of one chapter → a question that needs two or more of them
  not_covered  the 7 laws' scope → a question these laws do not answer (other law, decree, courts, off-topic)
Drafts go to testset/drafts.jsonl with their provenance (model, prompt hash, cost). Evidence quotes must be
exact substrings of the article text, and the share of question words copied from the article is measured
(`overlap`), so too-literal questions can be rewritten.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import anthropic

from .build import PROCESSED, ROOT
from .laws import LAWS

MODEL = "claude-opus-5-5"
EFFORT = "high"
PRICE_IN, PRICE_OUT = 4.0 / 1e6, 20.0 / 1e6  # Claude Opus 5.5, $ per token (2026-11-03)
OUT = ROOT / "testset" / "drafts.jsonl"
PROMPTS = ROOT / "prompts"
SKIP_CHAPTERS = re.compile(r"გარდამავალი|დასკვნითი")  # final and transitional provisions: nobody asks about these

PLANS = {
    # law: (single-article questions, multi-article questions); plus not-covered per kind
    "pilot": ({"labor-code": (2, 1), "tax-code": (2, 1), "civil-code": (2, 1), "admin-offences-code": (2, 0),
               "consumer-rights": (2, 1), "personal-data": (2, 0), "entrepreneurs": (2, 0)},
              {"other_law": 1, "subordinate_act": 1, "court_practice": 1, "off_topic": 1}),
    "full": ({"labor-code": (20, 10), "tax-code": (27, 13), "civil-code": (37, 18), "admin-offences-code": (27, 13),
              "consumer-rights": (13, 7), "personal-data": (17, 8), "entrepreneurs": (20, 10)},
             {"other_law": 25, "subordinate_act": 18, "court_practice": 10, "off_topic": 7}),
}

ANSWERABLE_SCHEMA = {
    "type": "object",
    "properties": {
        "skip": {"type": "boolean"},
        "skip_reason": {"type": "string"},
        "situation": {"type": "string"},
        "question": {"type": "string"},
        "answer": {"type": "string"},
        "evidence": {"type": "array", "items": {
            "type": "object",
            "properties": {"article_id": {"type": "string"}, "quotes": {"type": "array", "items": {"type": "string"}}},
            "required": ["article_id", "quotes"], "additionalProperties": False}},
    },
    "required": ["skip", "skip_reason", "situation", "question", "answer", "evidence"],
    "additionalProperties": False,
}
NOT_COVERED_SCHEMA = {
    "type": "object",
    "properties": {"situation": {"type": "string"}, "question": {"type": "string"},
                   "where_answered": {"type": "string"}},
    "required": ["situation", "question", "where_answered"],
    "additionalProperties": False,
}


# --- data -------------------------------------------------------------------------------------------

def load_articles(law_id: str) -> list[dict]:
    d = max((PROCESSED / law_id).glob("v*"), key=lambda p: int(p.name[1:]))
    return [json.loads(x) for x in (d / "articles.jsonl").read_text(encoding="utf-8").splitlines()]


def eligible(a: dict) -> bool:
    return (a["status"] == "in_force" and len(a["text"]) >= 150
            and not any(SKIP_CHAPTERS.search(h) for h in a["hierarchy"]))


def chapter(a: dict) -> str:
    return " > ".join(a["hierarchy"])


def article_block(a: dict) -> str:
    return (f"[{a['article_id']}] მუხლი {a['number_display']}. {a['title']}\n"
            f"(ადგილი კანონში: {chapter(a) or '—'})\n{a['text']}")


def plan_seeds(plan: str, seed: int = 20261125, avoid: set[str] | None = None) -> list[dict]:
    """Deterministic list of seeds: articles spread over chapters, alternating personal/general style.
    `avoid`: articles already used by earlier drafts; new seeds don't reuse them, so topics don't repeat."""
    rng = random.Random(seed)
    per_law, not_covered = PLANS[plan]
    avoid = set(avoid or ())
    seeds = []
    for law_id, (n_single, n_multi) in per_law.items():
        arts = [a for a in load_articles(law_id) if eligible(a)]
        by_ch: dict[str, list[dict]] = {}
        for a in arts:
            by_ch.setdefault(chapter(a), []).append(a)
        chapters = list(by_ch)
        rng.shuffle(chapters)
        # single: round-robin over chapters, a random article from each
        pools = {c: rng.sample(by_ch[c], len(by_ch[c])) for c in chapters}
        order = []
        while any(pools.values()):
            for c in chapters:
                if pools[c]:
                    order.append(pools[c].pop())
        order = [a for a in order if a["article_id"] not in avoid]
        for i, a in enumerate(order[: n_single * 2]):  # twice as many as needed: some get skipped
            seeds.append({"seed_id": f"single:{a['article_id']}", "kind": "single", "law_id": law_id,
                          "article_ids": [a["article_id"]], "style": "personal" if i % 5 in (0, 2, 4) else "general",
                          "reserve": i >= n_single})
        used = avoid | {a["article_id"] for a in order[:n_single]}
        # multi: a window of 3–5 neighbouring articles in one chapter, not overlapping articles used elsewhere
        rich = [c for c in chapters if len(by_ch[c]) >= 3]
        taken: set[str] = set()
        for i, c in enumerate((rich * 4)[: n_multi * 2]):
            group, best = by_ch[c], None
            for _ in range(30):
                size = min(len(group), rng.choice([3, 4, 5]))
                start = rng.randrange(len(group) - size + 1)
                window = group[start:start + size]
                while sum(len(a["text"]) for a in window) > 12000 and len(window) > 2:
                    window = window[:-1]
                sid = f"multi:{window[0]['article_id']}+{len(window)}"
                clash = sum(a["article_id"] in used for a in window)
                if sid not in taken and (best is None or clash < best[0]):
                    best = (clash, sid, window)
                if best and best[0] == 0:
                    break
            if best is None:
                continue
            _, sid, window = best
            taken.add(sid)
            used |= {a["article_id"] for a in window}
            seeds.append({"seed_id": sid, "kind": "multi", "law_id": law_id,
                          "article_ids": [a["article_id"] for a in window],
                          "style": "general" if i % 2 == 0 else "personal", "reserve": i >= n_multi})
    j = 0
    for kind, n in not_covered.items():
        for i in range(n):
            seeds.append({"seed_id": f"not_covered:{kind}:{i}", "kind": "not_covered", "law_id": None,
                          "article_ids": [], "nc_kind": kind, "style": "personal" if j % 2 == 0 else "general",
                          "reserve": False})
            j += 1
    return seeds


def scope_text() -> str:
    lines = []
    for law_id, law in LAWS.items():
        heads = []
        for a in load_articles(law_id):
            for h in a["hierarchy"]:
                if h not in heads:
                    heads.append(h)
        lines.append(f"## {law.title} ({law_id})\n" + "\n".join(f"- {h}" for h in heads))
    return "\n\n".join(lines)


# --- checks -----------------------------------------------------------------------------------------

WORD = re.compile(r"[ა-ჰ]+")


def _stems(text: str) -> set[str]:
    return {w[:5] for w in WORD.findall(text) if len(w) >= 4}


def overlap(question: str, article_texts: list[str]) -> float:
    """Share of the question's content words (crudely stemmed: first 5 letters, words of 4+ letters) that
    also appear in the gold article(s). High = the question copies the article's wording."""
    q = _stems(question)
    if not q:
        return 0.0
    art = set().union(*(_stems(t) for t in article_texts))
    return round(len(q & art) / len(q), 3)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def check_evidence(evidence: list[dict], texts: dict[str, str]) -> list[str]:
    problems = []
    for e in evidence:
        if e["article_id"] not in texts:
            problems.append(f"evidence cites an article not given: {e['article_id']}")
            continue
        body = _norm(texts[e["article_id"]])
        for q in e["quotes"]:
            if _norm(q) not in body:
                problems.append(f"quote not found in {e['article_id']}: {q[:60]}")
    return problems


# --- API --------------------------------------------------------------------------------------------

KEY_VAR = "LEGAL_AI_ANTHROPIC_API_KEY"


def project_client() -> anthropic.Anthropic:
    """A client that uses only this project's own key, from `.env` (git-ignored) or the environment.

    Deliberately ignores the general ANTHROPIC_API_KEY: on 2026-11-25 a key set globally in VS Code (from
    another organization) paid for $5.64 of drafting by mistake.
    """
    key = os.environ.get(KEY_VAR)
    env_file = ROOT / ".env"
    if not key and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == KEY_VAR:
                key = value.strip().strip("'\"")
    if not key:
        sys.exit(f"No {KEY_VAR}. Put your own key in {env_file} as {KEY_VAR}=sk-ant-... (the file is git-ignored).")
    return anthropic.Anthropic(api_key=key)


def call(client: anthropic.Anthropic, system: list[dict], user: str, schema: dict) -> tuple[dict, dict]:
    resp = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=system,
        messages=[{"role": "user", "content": user}],
        output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": schema}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if resp.stop_reason != "end_turn":
        raise RuntimeError(f"stop_reason={resp.stop_reason} {getattr(resp, 'stop_details', None)}")
    text = next(b.text for b in resp.content if b.type == "text")
    u = resp.usage
    tokens_in = u.input_tokens + (u.cache_creation_input_tokens or 0) * 1.25 + (u.cache_read_input_tokens or 0) * 0.1
    meta = {"model": resp.model, "request_id": resp._request_id, "input_tokens": u.input_tokens,
            "cache_read": u.cache_read_input_tokens or 0, "output_tokens": u.output_tokens,
            "cost_usd": round(tokens_in * PRICE_IN + u.output_tokens * PRICE_OUT, 4)}
    return json.loads(text), meta


NC_ANSWER = "ამ კითხვაზე პასუხი იმ კანონებში, რომლებსაც ვფარავ, არ არის."


def _draft(client, s: dict, ctx: dict, earlier_nc: list[str]) -> dict:
    rec = {"seed_id": s["seed_id"], "kind": s["kind"], "law_id": s["law_id"], "style": s["style"],
           "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "effort": EFFORT}
    if s["kind"] == "not_covered":
        avoid = ("\n\nQuestions already written for this kind (choose a clearly different topic):\n"
                 + "\n".join(f"- {q}" for q in earlier_nc)) if earlier_nc else ""
        out, meta = call(client, [{"type": "text", "text": ctx["sys_nc"], "cache_control": {"type": "ephemeral"}}],
                         f"kind: {s['nc_kind']}\nstyle: {s['style']}\n\nWrite one question.{avoid}", NOT_COVERED_SCHEMA)
        return rec | {"nc_kind": s["nc_kind"], "prompt_sha": ctx["sha"]["not_covered"], **out, "gold": [],
                      "answer": NC_ANSWER, "problems": []} | meta
    out, meta = call(client, [{"type": "text", "text": ctx["sys_answerable"]}], answerable_request(s, ctx),
                     ANSWERABLE_SCHEMA)
    return rec | finish_answerable(s, ctx, out) | meta


def answerable_request(s: dict, ctx: dict) -> str:
    """The user message for a single/multi seed (the system prompt is prompts/qgen_system.md)."""
    given = [ctx["articles"][i] for i in s["article_ids"]]
    task = ("Write one question answered by this article." if s["kind"] == "single" else
            "Write one question whose full answer needs at least two of these articles (cite each one you need "
            "in the evidence).")
    return f"Law: {LAWS[s['law_id']].title}\nstyle: {s['style']}\n{task}\n\n" + "\n\n---\n\n".join(article_block(a) for a in given)


def finish_answerable(s: dict, ctx: dict, out: dict) -> dict:
    """Checks on a drafted answerable question: evidence quotes exist in the articles, word overlap."""
    # evidence may quote the text or a Constitutional Court note on it (Civil 185)
    texts = {i: "\n".join([ctx["articles"][i]["text"], *ctx["articles"][i].get("court_notes", [])])
             for i in s["article_ids"]}
    gold = sorted({e["article_id"] for e in out["evidence"]})
    problems = [] if out["skip"] else check_evidence(out["evidence"], texts)
    if s["kind"] == "multi" and not out["skip"] and len(gold) < 2:
        problems.append("multi-article question cites only one article")
    return {"prompt_sha": ctx["sha"]["answerable"], "seed_articles": s["article_ids"], **out, "gold": gold,
            "problems": problems,
            "overlap": None if out["skip"] else overlap(out["question"], [texts[g] for g in gold if g in texts])}


def make_ctx() -> dict:
    sys_answerable = (PROMPTS / "qgen_system.md").read_text(encoding="utf-8")
    sys_nc = (PROMPTS / "qgen_not_covered.md").read_text(encoding="utf-8") + "\n\n# The 7 laws covered\n\n" + scope_text()
    return {"sys_answerable": sys_answerable, "sys_nc": sys_nc,
            "articles": {a["article_id"]: a for law_id in LAWS for a in load_articles(law_id)},
            "sha": {"answerable": hashlib.sha256(sys_answerable.encode()).hexdigest()[:12],
                    "not_covered": hashlib.sha256((PROMPTS / "qgen_not_covered.md").read_bytes()).hexdigest()[:12]}}


def remaining(plan: str, include_reserves: bool = False) -> tuple[list[dict], dict, dict]:
    """Seeds still needed to reach the plan's quotas (main seeds; reserves only if asked), given the drafts."""
    done = [json.loads(x) for x in OUT.read_text(encoding="utf-8").splitlines()] if OUT.exists() else []
    seen = {r["seed_id"] for r in done}
    avoid = {a for r in done for a in r.get("seed_articles", []) + r.get("gold", [])}
    got: dict[tuple, int] = {}
    for r in done:
        if not r.get("skip"):
            k = (r["kind"], r["law_id"] or r.get("nc_kind"))
            got[k] = got.get(k, 0) + 1
    per_law, nc = PLANS[plan]
    need = ({("single", l): s for l, (s, m) in per_law.items()} | {("multi", l): m for l, (s, m) in per_law.items()}
            | {("not_covered", k): n for k, n in nc.items()})
    left = {k: need[k] - got.get(k, 0) for k in need}
    out = []
    for s in plan_seeds(plan, avoid=avoid):
        k = (s["kind"], s["law_id"] or s.get("nc_kind"))
        if s["seed_id"] in seen or s["kind"] == "not_covered" or (s["reserve"] and not include_reserves):
            continue
        if left.get(k, 0) > 0:
            out.append(s)
            left[k] -= 1
    return out, need, got


def run(plan: str, limit_usd: float, workers: int = 6) -> None:
    import threading
    from concurrent.futures import ThreadPoolExecutor

    client = project_client()
    ctx = make_ctx()
    done = [json.loads(x) for x in OUT.read_text(encoding="utf-8").splitlines()] if OUT.exists() else []
    seen = {r["seed_id"] for r in done}
    avoid = {a for r in done for a in r.get("seed_articles", []) + r.get("gold", [])}
    key = lambda r: (r["kind"], r["law_id"] or r.get("nc_kind"))  # noqa: E731
    got: dict[tuple, int] = {}
    for r in done:
        if not r.get("skip"):
            got[key(r)] = got.get(key(r), 0) + 1
    per_law, nc = PLANS[plan]
    need = ({("single", l): s for l, (s, m) in per_law.items()} | {("multi", l): m for l, (s, m) in per_law.items()}
            | {("not_covered", k): n for k, n in nc.items()})
    seeds = [s for s in plan_seeds(plan, avoid=avoid) if s["seed_id"] not in seen]
    lock, state = threading.Lock(), {"spent": 0.0, "n": 0}
    OUT.parent.mkdir(parents=True, exist_ok=True)

    def record(rec: dict) -> None:
        with lock:
            state["spent"] += rec["cost_usd"]
            state["n"] += 1
            if not rec.get("skip"):
                got[key(rec)] = got.get(key(rec), 0) + 1
            with OUT.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            flag = ("SKIP " + rec.get("skip_reason", "")[:60]) if rec.get("skip") else (
                f"overlap {rec.get('overlap')}" + (f" PROBLEMS {rec['problems']}" if rec.get("problems") else ""))
            print(f"[{state['n']}] {rec['seed_id']}: ${rec['cost_usd']:.3f} {flag} (total ${state['spent']:.2f})", flush=True)

    def over_budget() -> bool:
        with lock:
            return state["spent"] >= limit_usd or state.get("fatal")

    def failed(s: dict, e: Exception) -> None:
        print(f"  {s['seed_id']}: FAILED {type(e).__name__}: {e}", file=sys.stderr, flush=True)
        if isinstance(e, (anthropic.AuthenticationError, anthropic.PermissionDeniedError)) or "credit balance" in str(e):
            with lock:
                if not state.get("fatal"):
                    print("stopping: this error won't fix itself (credits or key); rerun later to resume", flush=True)
                state["fatal"] = True

    def answerable_lane(s: dict) -> None:
        with lock:
            if got.get(key(s), 0) >= need[key(s)]:
                return
        if over_budget():
            return
        try:
            record(_draft(client, s, ctx, []))
        except (anthropic.APIError, RuntimeError, json.JSONDecodeError) as e:
            failed(s, e)

    def nc_lane(kind: str) -> None:
        earlier = [r["question"] for r in done if r.get("nc_kind") == kind]
        for s in [x for x in seeds if x.get("nc_kind") == kind]:
            if got.get(("not_covered", kind), 0) >= need[("not_covered", kind)] or over_budget():
                return
            try:
                rec = _draft(client, s, ctx, earlier)
            except (anthropic.APIError, RuntimeError, json.JSONDecodeError) as e:
                failed(s, e)
                continue
            earlier.append(rec["question"])
            record(rec)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(nc_lane, k) for k in nc]
        # main seeds first; reserves only fill gaps left by skipped seeds (checked again inside each lane)
        def pick(pool_seeds):  # exactly as many per law and kind as are still missing
            with lock:
                left = {k: need[k] - got.get(k, 0) for k in need}
            out = []
            for s in pool_seeds:
                if left.get(key(s), 0) > 0:
                    out.append(s)
                    left[key(s)] -= 1
            return out
        answerable = [s for s in seeds if s["kind"] != "not_covered"]
        futures += [pool.submit(answerable_lane, s) for s in pick([s for s in answerable if not s["reserve"]])]
        for f in futures:
            f.result()
        used_ids = {r["seed_id"] for r in done} | set()
        with OUT.open(encoding="utf-8") as fh:
            used_ids |= {json.loads(x)["seed_id"] for x in fh}
        for f in [pool.submit(answerable_lane, s) for s in pick([s for s in answerable if s["reserve"] and s["seed_id"] not in used_ids])]:
            f.result()
    short = {k: need[k] - got.get(k, 0) for k in need if got.get(k, 0) < need[k]}
    print(f"done: spent ${state['spent']:.2f} this run; {OUT.relative_to(ROOT)}" + (f"; still short: {short}" if short else ""))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", choices=sorted(PLANS), required=True)
    ap.add_argument("--limit-usd", type=float, default=5.0, help="stop after spending this much in one run")
    ap.add_argument("--dry-run", action="store_true", help="only list the seeds")
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.dry_run:
        for s in plan_seeds(args.plan):
            if not s["reserve"]:
                print(s["seed_id"], s["style"])
        return
    run(args.plan, args.limit_usd, args.workers)


if __name__ == "__main__":
    main()
