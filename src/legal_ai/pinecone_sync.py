"""Search records for Pinecone, built from the processed laws in git (data/processed stays the backup).

    uv run python -m legal_ai.pinecone_sync bm25check      # offline: sparse dot product == BM25, on the dev questions
    uv run python -m legal_ai.pinecone_sync vocab          # writes web/api/_bm25.json (token index + idf + avgdl)

One record per chunk (in force and future versions alike). Which ones a search may return depends on the date,
so it is decided when a question is asked, with two numeric date fields (YYYYMMDD), the same rule as
webdata.build:
  hide_from  in-force chunk: the date a future version fully replaces its article (else 99999999)
  show_from  future-version chunk: 0, or for "(ამოღებულია)"-only versions their effective date
  search filter: hide_from > today AND show_from <= today

Keyword search is stored as sparse vectors that reproduce BM25 exactly (k1 1.5, b 0.75, 6-letter prefixes over
header + text): a chunk's value for a token is BM25's term-frequency part, a question's value is the token's
idf, so their dot product is the BM25 score. avgdl is frozen in _bm25.json so a law update only rewrites its own
chunks; token indexes come from that file's vocabulary (new tokens appended, never renumbered).
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter

import numpy as np

from .build import PROCESSED, ROOT
from .retrieval import tokens
from .webdata import LAWS, REPEAL_ONLY, _jsonl, latest

BM25_FILE = ROOT / "web" / "api" / "_bm25.json"
K1, B, MODE = 1.5, 0.75, "prefix6"
NEVER = 99999999


def ymd(day: str | None) -> int:
    return int(day.replace("-", "")) if day else NEVER


def law_records(law_id: str) -> list[dict]:
    """Every chunk of the law's latest version with its vector and date fields (no sparse values yet)."""
    d = latest(law_id)
    law = json.loads((d / "law.json").read_text(encoding="utf-8"))
    arts = _jsonl(d / "articles.jsonl")
    cs = _jsonl(d / "chunks.jsonl")
    ids = json.loads((d / "embeddings.ids.json").read_text(encoding="utf-8"))
    emb = np.load(d / "embeddings.npy")
    assert ids == [c["chunk_id"] for c in cs], f"{law_id}: embeddings do not match the chunks; re-run embed"
    replaced_on: dict[str, int] = {}
    for a in arts:
        for p in a["pending"]:
            if p["replaces_article"] and p["effective_from"]:
                day = ymd(p["effective_from"])
                replaced_on[a["article_id"]] = min(day, replaced_on.get(a["article_id"], NEVER))
    out = []
    for c, v in zip(cs, emb):
        pending = c["status"] == "pending"
        repeal_only = pending and bool(REPEAL_ONLY.match(c["text"]))
        out.append({
            "id": c["chunk_id"], "article_id": c["article_id"], "law_id": law_id,
            "version": int(law["publication_index"]), "header": c["header"], "text": c["text"],
            "status": c["status"], "effective_from": c["effective_from"] or "",
            "repeal_only": repeal_only,
            "hide_from": NEVER if pending else replaced_on.get(c["article_id"], NEVER),
            "show_from": (ymd(c["effective_from"]) if repeal_only else 0) if pending else 0,
            "dense": [float(x) for x in v],
        })
    return out


def all_records() -> list[dict]:
    return [r for law_id in LAWS for r in law_records(law_id)]


def doc_tokens(r: dict) -> list[str]:
    return tokens(f"{r['header']}\n{r['text']}", MODE)


def load_bm25() -> dict | None:
    return json.loads(BM25_FILE.read_text(encoding="utf-8")) if BM25_FILE.exists() else None


def build_vocab(records: list[dict], old: dict | None = None, refresh_avgdl: bool = False) -> dict:
    """Token index (stable: existing tokens keep their number), idf over the current records, frozen avgdl."""
    docs = [doc_tokens(r) for r in records]
    df = Counter(t for d in docs for t in set(d))
    index = {t: v[0] for t, v in (old or {}).get("vocab", {}).items()}
    nxt = max(index.values(), default=-1) + 1
    for t in sorted(df):
        if t not in index:
            index[t], nxt = nxt, nxt + 1
    n = len(docs)
    avgdl = old["avgdl"] if old and not refresh_avgdl else float(np.mean([len(d) for d in docs]))
    vocab = {t: [i, round(math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5)), 6) if t in df else 0.0]
             for t, i in index.items()}
    return {"k1": K1, "b": B, "mode": MODE, "avgdl": avgdl, "docs": n, "vocab": vocab}


def doc_sparse(r: dict, bm: dict) -> dict:
    toks = doc_tokens(r)
    tf, L = Counter(toks), len(toks)
    pairs = sorted((bm["vocab"][t][0], n * (K1 + 1) / (n + K1 * (1 - B + B * L / bm["avgdl"]))) for t, n in tf.items())
    return {"indices": [i for i, _ in pairs], "values": [float(x) for _, x in pairs]}


def query_sparse(q: str, bm: dict) -> dict:
    pairs = sorted((bm["vocab"][t][0], bm["vocab"][t][1]) for t in set(tokens(q, MODE))
                   if t in bm["vocab"] and bm["vocab"][t][1] > 0)
    return {"indices": [i for i, _ in pairs], "values": [x for _, x in pairs]}


def bm25check() -> None:
    """Offline proof that the sparse vectors give the same scores as retrieval.BM25 on the same chunks."""
    from . import evalret as E
    from .retrieval import BM25

    records = all_records()
    bm = build_vocab(records, refresh_avgdl=True)
    corpus = [{"header": r["header"], "text": r["text"]} for r in records]
    ref = BM25(mode=MODE).search(corpus, [q["question"] for q in E.load_questions("dev")])
    sparse = [doc_sparse(r, bm) for r in records]
    worst, same_top = 0.0, 0
    for q, want in zip(E.load_questions("dev"), ref):
        qs = dict(zip(*query_sparse(q["question"], bm).values()))
        got = sorted(((i, sum(qs.get(j, 0.0) * v for j, v in zip(s["indices"], s["values"])))
                      for i, s in enumerate(sparse)), key=lambda x: -x[1])[:len(want)]
        worst = max(worst, max(abs(a[1] - b[1]) for a, b in zip(got, want)) if want else 0.0)
        same_top += [i for i, _ in got[:10]] == [i for i, _ in want[:10]]
    print(f"{len(records)} chunks, {len(bm['vocab'])} tokens; largest score difference {worst:.2e}; "
          f"identical top 10 on {same_top}/{len(ref)} dev questions")


def write_vocab(refresh_avgdl: bool = False) -> None:
    bm = build_vocab(all_records(), load_bm25(), refresh_avgdl)
    BM25_FILE.write_text(json.dumps(bm, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{BM25_FILE.relative_to(ROOT)}: {len(bm['vocab'])} tokens, avgdl {bm['avgdl']:.1f}, "
          f"{BM25_FILE.stat().st_size / 1e6:.2f} MB")


# --- Pinecone ---------------------------------------------------------------------------------------

INDEX, NAMESPACE = "georgian-legal", "laws"
STATE_FILE = ROOT / "data" / "pinecone_state.json"  # what was last synced per law (committed by the daily job)
KEY_VAR = "PINECONE_API_KEY"
SCHEMA = {"fields": {"dense": {"type": "dense_vector", "dimension": 384, "metric": "cosine"},
                     "bm25": {"type": "sparse_vector"}}}
META = ["article_id", "law_id", "version", "header", "text", "status", "effective_from", "repeal_only",
        "hide_from", "show_from"]


def api_key() -> str:
    """PINECONE_API_KEY from the environment (GitHub Actions) or the project's .env; never printed."""
    import os
    key = os.environ.get(KEY_VAR)
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith(f"{KEY_VAR}="):
                key = line.split("=", 1)[1].strip().strip("'\"")
    if not key:
        raise RuntimeError(f"{KEY_VAR} is not set (project .env, or the GitHub Actions secret)")
    return key


def index():
    from pinecone import Pinecone
    return Pinecone(api_key=api_key()).index(name=INDEX)


def create() -> None:
    from pinecone import Pinecone
    pc = Pinecone(api_key=api_key())
    if pc.indexes.exists(INDEX):
        print(f"{INDEX} exists")
        return
    pc.indexes.create(name=INDEX, schema=SCHEMA,
                      deployment={"deployment_type": "managed", "cloud": "aws", "region": "us-east-1"})
    print(f"created {INDEX}")


def law_fingerprint(records: list[dict], bm: dict) -> str:
    """Changes whenever anything uploaded for the law would change (text, dates, vectors, avgdl)."""
    import hashlib
    h = hashlib.sha256(f"{bm['avgdl']}|{K1}|{B}|{MODE}".encode())
    for r in records:
        h.update(json.dumps([r["id"]] + [r[k] for k in META], ensure_ascii=False).encode())
        h.update(np.asarray(r["dense"], dtype=np.float32).tobytes())
    return h.hexdigest()[:16]


def documents(records: list[dict], bm: dict, sync_id: str) -> list[dict]:
    return [{"_id": r["id"], "dense": r["dense"], "bm25": doc_sparse(r, bm), "sync_id": sync_id,
             **{k: r[k] for k in META}} for r in records]


def sync(laws: list[str] | None = None, force: bool = False) -> list[str]:
    """Upload every law whose records changed since the last sync; returns the laws uploaded.

    New records go in first, then the law's records from earlier syncs are deleted (sync_id differs), so a
    search never finds the law missing. The vocabulary file is rewritten first: new tokens need an index."""
    write_vocab()
    bm = load_bm25()
    state = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
    idx, done = index(), []
    for law_id in laws or LAWS:
        records = law_records(law_id)
        fp = law_fingerprint(records, bm)
        if not force and state.get(law_id, {}).get("sync_id") == fp:
            continue
        res = idx.documents.batch_upsert(namespace=NAMESPACE, documents=documents(records, bm, fp),
                                          batch_size=100, show_progress=False)
        if res.failed_items:
            raise RuntimeError(f"{law_id}: {len(res.failed_items)} records were not uploaded: {res.errors[:2]}")
        idx.documents.delete(namespace=NAMESPACE,
                             filter={"$and": [{"law_id": {"$eq": law_id}}, {"sync_id": {"$ne": fp}}]})
        state[law_id] = {"sync_id": fp, "version": records[0]["version"], "records": len(records)}
        STATE_FILE.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
        done.append(law_id)
        print(f"{law_id}: {len(records)} records uploaded (sync {fp})")
    return done


def check() -> bool:
    """Every law's current records are in Pinecone with the synced fingerprint, and nothing else is."""
    state = json.loads(STATE_FILE.read_text(encoding="utf-8")) if STATE_FILE.exists() else {}
    idx, ok, expected = index(), True, 0
    for law_id in LAWS:
        ids = [r["id"] for r in law_records(law_id)]
        expected += len(ids)
        found = {}
        for i in range(0, len(ids), 200):
            got = idx.documents.fetch(namespace=NAMESPACE, ids=ids[i:i + 200], include_fields=["sync_id"])
            found.update({d.id: d.sync_id for d in got.documents.values()} if isinstance(got.documents, dict)
                         else {d.id: d.sync_id for d in got.documents})
        want = state.get(law_id, {}).get("sync_id")
        bad = [x for x in ids if found.get(x) != want]
        ok &= not bad
        print(f"{law_id}: {len(ids) - len(bad)}/{len(ids)} records current" + (f", e.g. missing {bad[:3]}" if bad else ""))
    total = index().describe_namespace(name=NAMESPACE).record_count
    ok &= total == expected
    print(f"namespace {NAMESPACE}: {total} records, expected {expected}" + ("" if total == expected else "  ← MISMATCH"))
    return ok


def main() -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("bm25check")
    v = sub.add_parser("vocab")
    v.add_argument("--refresh-avgdl", action="store_true")
    sub.add_parser("create")
    s = sub.add_parser("sync")
    s.add_argument("laws", nargs="*")
    s.add_argument("--force", action="store_true")
    sub.add_parser("check")
    a = p.parse_args()
    if a.cmd == "bm25check":
        bm25check()
    elif a.cmd == "vocab":
        write_vocab(a.refresh_avgdl)
    elif a.cmd == "create":
        create()
    elif a.cmd == "sync":
        sync(a.laws or None, a.force)
    elif a.cmd == "check":
        raise SystemExit(0 if check() else 1)


if __name__ == "__main__":
    main()
