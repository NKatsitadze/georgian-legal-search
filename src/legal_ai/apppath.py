"""App-path check (Phase 3): does search still work when the app runs the model the way the app will?

    uv run python -m legal_ai.apppath          # model variants (Python vs browser model, int8)
    uv run python -m legal_ai.apppath --site   # the real site's search code end to end

The free app (option A) runs georgian-e5-small-lite, 8-bit ONNX, in the visitor's browser with Transformers.js,
and keeps the chunk vectors as 8-bit integers. This embeds every question and chunk that way (through Node,
experiments/apppath/embed.mjs, same library and version as the browser) and compares with the Python model used
in all experiments: vector similarity, and nDCG / hit@5 on dev and test for e5 alone and e5 + BM25.
"""

from __future__ import annotations

import json
import subprocess

import numpy as np

from . import evalret as E
from . import retrieval as R
from .build import ROOT

DIR = ROOT / "experiments" / "apppath"


class Fixed:
    """A dense searcher over precomputed vectors (questions looked up by text)."""

    def __init__(self, qtexts, qvecs, cvecs):
        self.q, self.c, self.name = {t: v for t, v in zip(qtexts, qvecs)}, cvecs, "fixed"

    def search(self, corpus, queries):
        out = []
        for row in np.stack([self.q[t] for t in queries]) @ self.c.T:
            idx = np.argsort(-row)[:R.TOP]
            out.append([(int(i), float(row[i])) for i in idx])
        return out


def node_embed(texts: list[str], name: str) -> np.ndarray:
    out = DIR / f"{name}.f32"
    if not out.exists():
        (DIR / f"{name}.json").write_text(json.dumps(texts, ensure_ascii=False), encoding="utf-8")
        subprocess.run(["node", "embed.mjs", f"{name}.json", f"{name}.f32"], cwd=DIR, check=True)
        (DIR / f"{name}.json").unlink()
    return np.fromfile(out, dtype=np.float32).reshape(len(texts), 384)


def int8(v: np.ndarray) -> np.ndarray:
    """Per-vector symmetric 8-bit quantization, as the app stores chunk vectors; returned dequantized."""
    scale = np.abs(v).max(axis=1, keepdims=True) / 127
    return (np.round(v / scale).astype(np.int8).astype(np.float32) * scale)


def main() -> None:
    corpus = R.load_corpus()
    qs = E.load_questions("all")
    qtexts = list(dict.fromkeys(q["question"] for q in qs))
    py = R.Dense(E.E5)
    cpy = py.corpus_vectors(corpus)
    qpy = py.model().encode(qtexts, normalize_embeddings=True, convert_to_numpy=True)
    qjs = node_embed(qtexts, "queries")
    cjs = node_embed(py._texts(corpus), "chunks")
    cos_q, cos_c = (qpy * qjs).sum(1), (cpy * cjs).sum(1)
    print(f"cosine(Python full, browser lite 8-bit): questions mean {cos_q.mean():.4f} min {cos_q.min():.4f}; "
          f"chunks mean {cos_c.mean():.4f} min {cos_c.min():.4f}")
    variants = {
        "python (all experiments)": Fixed(qtexts, qpy, cpy),
        "browser questions, python chunks": Fixed(qtexts, qjs, cpy),
        "browser questions, browser chunks": Fixed(qtexts, qjs, cjs),
        "browser, chunks stored int8": Fixed(qtexts, qjs, int8(cjs)),
        "browser questions, python chunks stored int8 (the app)": Fixed(qtexts, qjs, int8(cpy)),
    }
    bm = R.BM25("prefix6")
    rows = []
    for split in ("dev", "test"):
        sq = E.load_questions(split)
        for name, dense in variants.items():
            for label, system in ((name, dense), (name + " + BM25", R.Hybrid(dense, bm))):
                ranks = system.search(corpus, [q["question"] for q in sq])
                sc = [E.score(E.article_ranking(corpus, r), q["gold"]) for r, q in zip(ranks, sq)]
                rows.append((split, label, np.mean([s["ndcg@10"] for s in sc]), np.mean([s["hit@5"] for s in sc])))
    lines = ["| split | setup | nDCG@10 | hit@5 |", "|---|---|---|---|"]
    lines += [f"| {s} | {n} | {a:.3f} | {b:.3f} |" for s, n, a, b in rows]
    report = "\n".join(lines)
    (DIR / "RESULTS.md").write_text("# App-path check\n\nCosine similarity (Python full vs browser lite 8-bit): "
                                    f"questions mean {cos_q.mean():.4f} (min {cos_q.min():.4f}), chunks mean "
                                    f"{cos_c.mean():.4f} (min {cos_c.min():.4f}). Original labels.\n\n" + report + "\n",
                                    encoding="utf-8")
    print(report)


def site() -> None:
    """The real site end to end: web/search.js over web/data through Transformers.js (experiments/apppath/parity.mjs)."""
    qs = E.load_questions("all")
    texts = list(dict.fromkeys(q["question"] for q in qs))
    (DIR / "site_questions.json").write_text(json.dumps(texts, ensure_ascii=False), encoding="utf-8")
    subprocess.run(["node", "parity.mjs", "site_questions.json", "site_rankings.json"], cwd=DIR, check=True)
    ranks = json.loads((DIR / "site_rankings.json").read_text(encoding="utf-8"))
    for f in ("site_questions.json", "site_rankings.json"):
        (DIR / f).unlink()
    lines = ["", "## The site end to end (web/search.js + web/data, Transformers.js)", "",
             "| split | nDCG@10 | hit@5 | recall@20 |", "|---|---|---|---|"]
    for split in ("dev", "test"):
        sc = [E.score(ranks[q["question"]], q["gold"]) for q in E.load_questions(split)]
        lines.append(f"| {split} | {np.mean([s['ndcg@10'] for s in sc]):.3f} | {np.mean([s['hit@5'] for s in sc]):.3f} "
                     f"| {np.mean([s['recall@20'] for s in sc]):.3f} |")
    with (DIR / "RESULTS.md").open("a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    import sys
    site() if "--site" in sys.argv else main()
