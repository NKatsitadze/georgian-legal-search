"""Embed a law's chunks with the search model, and a quick search for smoke tests.

    uv run python -m legal_ai.embed labor-code                 # writes embeddings.npy next to chunks.jsonl
    uv run python -m legal_ai.embed labor-code --query "…"     # top results for a question

No "query:"/"passage:" prefixes: georgian-e5-small scored better without them on its benchmark.
Phase 3 re-tests that choice on legal text.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .build import EMBEDDING_MODEL, PROCESSED


def latest_dir(law_id: str) -> Path:
    return max((PROCESSED / law_id).glob("v*"), key=lambda p: int(p.name[1:]))


def load_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBEDDING_MODEL, device="cpu")


def embed(law_id: str, model=None) -> Path:
    d = latest_dir(law_id)
    chunks = [json.loads(x) for x in (d / "chunks.jsonl").read_text(encoding="utf-8").splitlines()]
    model = model or load_model()
    texts = [f"{c['header']}\n{c['text']}" for c in chunks]
    vecs = model.encode(texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False)
    np.save(d / "embeddings.npy", vecs.astype(np.float32))
    (d / "embeddings.ids.json").write_text(json.dumps([c["chunk_id"] for c in chunks]), encoding="utf-8")
    return d


def search(law_id: str, queries: list[str], k: int = 3, model=None) -> None:
    d = latest_dir(law_id)
    chunks = {json.loads(x)["chunk_id"]: json.loads(x) for x in (d / "chunks.jsonl").read_text(encoding="utf-8").splitlines()}
    ids = json.loads((d / "embeddings.ids.json").read_text(encoding="utf-8"))
    vecs = np.load(d / "embeddings.npy")
    model = model or load_model()
    q = model.encode(queries, normalize_embeddings=True)
    for query, qv in zip(queries, q):
        scores = vecs @ qv
        print(f"\nQ: {query}")
        for i in np.argsort(-scores)[:k]:
            c = chunks[ids[i]]
            print(f"   {scores[i]:.3f}  {c['chunk_id']:22s} {c['header'].split(' | ')[-1][:70]}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("law_id")
    ap.add_argument("--query", action="append")
    args = ap.parse_args()
    model = load_model()
    if args.query:
        search(args.law_id, args.query, model=model)
    else:
        print(f"wrote {embed(args.law_id, model)}/embeddings.npy")


if __name__ == "__main__":
    main()
