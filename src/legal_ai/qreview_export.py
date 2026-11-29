"""Prepare drafted test questions for the review page: review/questions.json.

    uv run python -m legal_ai.qreview_export

For each draft: the question, situation and short answer, the gold article(s) in full with the evidence
quotes, and the word-copy score. For "not covered" questions: the top articles our own search finds in the
7 laws, so the reviewer can confirm none of them answers the question.
"""

from __future__ import annotations

import json

import numpy as np

from .build import ROOT
from .embed import latest_dir, load_model
from .laws import LAWS
from .qgen import OUT as DRAFTS
from .qgen import load_articles

OUT = ROOT / "review" / "questions.json"
TOP = 6


def _article_card(a: dict, quotes: list[str] | None = None) -> dict:
    return {"article_id": a["article_id"], "law_title": LAWS[a["law_id"]].title, "number": a["number_display"],
            "title": a["title"], "place": a["hierarchy"], "text": a["text"], "quotes": quotes or [],
            "source_url": a["source_url"]}


def export() -> None:
    drafts = [json.loads(x) for x in DRAFTS.read_text(encoding="utf-8").splitlines()]
    drafts = [d for d in drafts if not d.get("skip")]
    articles = {a["article_id"]: a for law_id in LAWS for a in load_articles(law_id)}

    # vector index over all chunks of the 7 laws (for "not covered" checks)
    ids, vecs = [], []
    for law_id in LAWS:
        d = latest_dir(law_id)
        ids += json.loads((d / "embeddings.ids.json").read_text(encoding="utf-8"))
        vecs.append(np.load(d / "embeddings.npy"))
    vecs = np.vstack(vecs)
    nc = [d for d in drafts if d["kind"] == "not_covered"]
    qv = load_model().encode([d["question"] for d in nc], normalize_embeddings=True) if nc else []
    hits = {}
    for d, v in zip(nc, qv):
        found = []
        for i in np.argsort(-(vecs @ v)):
            aid = ids[i].split("#")[0].split("~")[0]
            if aid not in [f["article_id"] for f in found]:
                found.append(_article_card(articles[aid]) | {"score": round(float(vecs[i] @ v), 3)})
            if len(found) == TOP:
                break
        hits[d["seed_id"]] = found

    items = []
    for d in drafts:
        quotes = {e["article_id"]: e["quotes"] for e in d.get("evidence", [])}
        items.append({
            "id": d["seed_id"], "kind": d["kind"], "nc_kind": d.get("nc_kind"), "style": d["style"],
            "law_id": d["law_id"], "law_title": LAWS[d["law_id"]].title if d["law_id"] else None,
            "situation": d["situation"], "question": d["question"], "answer": d["answer"],
            "where_answered": d.get("where_answered"), "overlap": d.get("overlap"), "problems": d.get("problems", []),
            "gold": [_article_card(articles[g], quotes.get(g)) for g in d.get("gold", [])],
            "other_seed_articles": [a for a in d.get("seed_articles", []) if a not in d.get("gold", [])],
            "search_hits": hits.get(d["seed_id"], []),
            "model": d.get("model"),
        })
    OUT.write_text("[\n" + ",\n".join(json.dumps(i, ensure_ascii=False) for i in items) + "\n]\n", encoding="utf-8")
    print(f"→ {OUT.relative_to(ROOT)}: {len(items)} questions, {OUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    export()
