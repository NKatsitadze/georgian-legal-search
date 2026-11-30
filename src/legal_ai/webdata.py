"""Build the static search site's data files from the processed laws: web/data/.

    uv run python -m legal_ai.webdata

Writes:
  meta.json            laws (title, matsne version, date, link), counts, model, build and check dates
  chunks.json          what the browser searches: [article_id, header, text, status, effective_from] per chunk
  vectors.i8           chunk vectors from the full georgian-e5-small model (the same as in every experiment),
  scales.f32           stored as 8-bit integers with one scale per chunk (app-path check: no loss in search)
  articles/<law>.json  full articles for the article view (current text, future versions, court notes, links)
and web/api/_prompt.js, the AI-rewrite prompt for the server function (from prompts/rewrite.md).

Left out of the search: future versions that only say an article will be repealed ("მუხლი 661. (ამოღებულია)");
they carry no searchable content and took candidate slots in Phase 3. The article view still shows them.
"""

from __future__ import annotations

import json
import re
from datetime import date

import numpy as np

from .build import PROCESSED, ROOT

OUT = ROOT / "web" / "data"
LAWS = ["labor-code", "tax-code", "civil-code", "admin-offences-code", "consumer-rights", "personal-data",
        "entrepreneurs"]
SHORT = {"labor-code": "შრომის კოდექსი", "tax-code": "საგადასახადო კოდექსი", "civil-code": "სამოქალაქო კოდექსი",
         "admin-offences-code": "ადმინისტრაციულ სამართალდარღვევათა კოდექსი",
         "consumer-rights": "მომხმარებლის უფლებების დაცვის შესახებ", "personal-data": "პერსონალურ მონაცემთა დაცვის შესახებ",
         "entrepreneurs": "მეწარმეთა შესახებ"}
REPEAL_ONLY = re.compile(r"^\s*მუხლი\s+\S+\s*\.?\s*\(\s*ამოღებულია\s*\)\s*$")


def _jsonl(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def latest(law_id: str):
    return max((PROCESSED / law_id).glob("v*"), key=lambda p: int(p.name[1:]))


def build(checked: str | None = None) -> None:
    """`checked`: the date all 7 laws were last checked on matsne (default today; the daily job passes the old
    date when a check failed, so the site's freshness note never claims more than was done)."""
    (OUT / "articles").mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    chunks, vecs, laws, skipped, due = [], [], [], 0, 0
    for law_id in LAWS:
        d = latest(law_id)
        law = json.loads((d / "law.json").read_text(encoding="utf-8"))
        arts = _jsonl(d / "articles.jsonl")
        cs = _jsonl(d / "chunks.jsonl")
        ids = json.loads((d / "embeddings.ids.json").read_text(encoding="utf-8"))
        emb = np.load(d / "embeddings.npy")
        assert ids == [c["chunk_id"] for c in cs], f"{law_id}: embeddings do not match the chunks; re-run embed"
        # Future versions whose date has come are in force now, even before matsne publishes a new consolidated
        # text: they are shown as in force, and an old text they fully replace leaves the search.
        replaced = {a["article_id"] for a in arts for p in a["pending"]
                    if p["replaces_article"] and p["effective_from"] and p["effective_from"] <= today}
        for c, v in zip(cs, emb):
            status, now_due = c["status"], c["status"] == "pending" and c["effective_from"] and c["effective_from"] <= today
            if status == "pending" and not now_due and REPEAL_ONLY.match(c["text"]):
                skipped += 1
                continue
            if status != "pending" and c["article_id"] in replaced:
                continue
            if now_due:
                status, due = "in_force_new", due + 1
                if REPEAL_ONLY.match(c["text"]):
                    status = "repealed"
            chunks.append([c["article_id"], c["header"], c["text"], status, c["effective_from"]])
            vecs.append(v)
        view = [{"id": a["article_id"], "n": a["number_display"], "title": a["title"], "place": a["hierarchy"],
                 "status": a["status"], "text": a["text"], "pending": a["pending"], "notes": a["court_notes"],
                 "links": a["annotations"]} for a in arts]
        (OUT / "articles" / f"{law_id}.json").write_text(json.dumps(view, ensure_ascii=False, separators=(",", ":")),
                                                         encoding="utf-8")
        laws.append({"id": law_id, "title": law["title"], "short": SHORT[law_id], "matsne_id": law["matsne_id"],
                     "version": law["publication_index"], "date": law["publication_date"],
                     "url": f"https://matsne.gov.ge/ka/document/view/{law['matsne_id']}?publication={law['publication_index']}",
                     "articles": len(arts), "in_force": sum(a["status"] == "in_force" for a in arts)})
    v = np.stack(vecs).astype(np.float32)
    scale = np.abs(v).max(axis=1) / 127
    (OUT / "vectors.i8").write_bytes(np.round(v / scale[:, None]).astype(np.int8).tobytes())
    (OUT / "scales.f32").write_bytes(scale.astype("<f4").tobytes())
    (OUT / "chunks.json").write_text(json.dumps(chunks, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # The rewrite prompt is shipped to the server function as a module (single source: prompts/rewrite.md).
    prompt = (ROOT / "prompts" / "rewrite.md").read_text(encoding="utf-8")
    (ROOT / "web" / "api" / "_prompt.js").write_text(
        "// Generated by `uv run python -m legal_ai.webdata` from prompts/rewrite.md. Do not edit.\n"
        f"export const PROMPT = {json.dumps(prompt, ensure_ascii=False)};\n", encoding="utf-8")
    meta = {"built": today, "checked": checked or today, "model": "nkatsitadze/georgian-e5-small-lite",
            "dims": int(v.shape[1]), "chunks": len(chunks), "laws": laws}
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"{len(chunks)} chunks ({skipped} repeal-only future versions left out, {due} future versions now in force), "
          f"{sum(l['articles'] for l in laws)} articles, {size / 1e6:.1f} MB in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    build()
