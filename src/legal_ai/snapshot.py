"""Freeze the benchmark corpus (Phase 3): benchmark/snapshot/.

    uv run python -m legal_ai.snapshot

The live dataset changes when the laws change, but a benchmark must not: the test questions' labels refer to
these exact texts. The snapshot holds every search chunk (in-force and future text), a small article table,
and a manifest with each law's version and the SHA-256 of the files it was built from. Retrieval experiments
read only the snapshot, never data/processed.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date

from .build import PROCESSED, ROOT
from .laws import LAWS

OUT = ROOT / "benchmark" / "snapshot"


def _sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    chunks, articles, laws = [], [], []
    for law_id in LAWS:
        d = max((PROCESSED / law_id).glob("v*"), key=lambda p: int(p.name[1:]))
        meta = json.loads((d / "law.json").read_text(encoding="utf-8"))
        for x in (d / "chunks.jsonl").read_text(encoding="utf-8").splitlines():
            c = json.loads(x)
            chunks.append({k: c[k] for k in ("chunk_id", "article_id", "law_id", "header", "text", "status",
                                             "effective_from")})
        for x in (d / "articles.jsonl").read_text(encoding="utf-8").splitlines():
            a = json.loads(x)
            articles.append({k: a[k] for k in ("article_id", "law_id", "number_display", "title", "status",
                                               "source_url")})
        laws.append({"law_id": law_id, "title": meta["title"], "matsne_id": meta["matsne_id"],
                     "version": meta["publication_index"], "consolidated": meta["publication_date"],
                     "raw_html_sha256": meta["raw_html_sha256"], "raw_pdf_sha256": meta["raw_pdf_sha256"],
                     "articles_sha256": _sha(d / "articles.jsonl"), "chunks_sha256": _sha(d / "chunks.jsonl")})
    (OUT / "chunks.jsonl").write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in chunks), encoding="utf-8")
    (OUT / "articles.jsonl").write_text("".join(json.dumps(a, ensure_ascii=False) + "\n" for a in articles), encoding="utf-8")
    (OUT / "manifest.json").write_text(json.dumps({
        "created": date.today().isoformat(), "laws": laws, "chunks": len(chunks), "articles": len(articles),
        "chunks_sha256": _sha(OUT / "chunks.jsonl"),
        "note": "Benchmark corpus. Test-question labels (testset/questions.jsonl) refer to these article IDs.",
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"→ {OUT.relative_to(ROOT)}: {len(chunks)} chunks, {len(articles)} articles, {len(laws)} laws")


if __name__ == "__main__":
    snapshot()
