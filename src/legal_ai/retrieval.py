"""Search methods compared in Phase 3. Each one ranks the benchmark's chunks for a list of questions.

All read the frozen corpus (benchmark/snapshot/chunks.jsonl). Dense methods cache the corpus vectors in
experiments/cache/ (git-ignored), keyed by model and text variant, so reruns are fast.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from .build import ROOT

SNAPSHOT = ROOT / "benchmark" / "snapshot" / "chunks.jsonl"
CACHE = ROOT / "experiments" / "cache"
TOP = 100  # chunks returned per question


def load_corpus() -> list[dict]:
    return [json.loads(x) for x in SNAPSHOT.read_text(encoding="utf-8").splitlines()]


def _device() -> str:
    import torch
    return "mps" if torch.backends.mps.is_available() else "cpu"


# --- dense -------------------------------------------------------------------------------------------

class Dense:
    """Embedding search: cosine similarity between the question and each chunk."""

    def __init__(self, model: str, query_prefix: str = "", passage_prefix: str = "", header: bool = True,
                 batch_size: int = 32):
        self.model_name, self.qp, self.pp, self.header, self.bs = model, query_prefix, passage_prefix, header, batch_size
        self.name = f"dense:{model.split('/')[-1]}" + (":prefixes" if query_prefix or passage_prefix else "") \
            + ("" if header else ":no-header")
        self._model = None

    def model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name, device=_device())
        return self._model

    def _texts(self, corpus):
        return [self.pp + (f"{c['header']}\n{c['text']}" if self.header else c["text"]) for c in corpus]

    def corpus_vectors(self, corpus) -> np.ndarray:
        texts = self._texts(corpus)
        key = hashlib.sha256((self.model_name + "\x00" + "\x01".join(texts)).encode()).hexdigest()[:16]
        path = CACHE / f"{self.model_name.replace('/', '__')}-{key}.npy"
        if path.exists():
            return np.load(path)
        vecs = self.model().encode(texts, batch_size=self.bs, normalize_embeddings=True, show_progress_bar=True,
                                   convert_to_numpy=True).astype(np.float32)
        CACHE.mkdir(parents=True, exist_ok=True)
        np.save(path, vecs)
        return vecs

    def search(self, corpus, queries: list[str]) -> list[list[tuple[int, float]]]:
        vecs = self.corpus_vectors(corpus)
        q = self.model().encode([self.qp + x for x in queries], normalize_embeddings=True, convert_to_numpy=True)
        out = []
        for row in q @ vecs.T:
            idx = np.argsort(-row)[:TOP]
            out.append([(int(i), float(row[i])) for i in idx])
        return out


# --- keyword (BM25) ----------------------------------------------------------------------------------

WORD = re.compile(r"[ა-ჰ]+|[a-z]+|\d+")
# Georgian case endings and postpositions written onto the word, longest first (plural "-ებ-" included).
SUFFIXES = sorted({
    "ებისთვის", "ისთვის", "თვის", "ებისგან", "ისგან", "გან", "ებიდან", "იდან", "დან", "ებამდე", "ამდე", "მდე",
    "ებში", "ში", "ებზე", "ზე", "ებთან", "თან", "ებით", "ით", "ებად", "ად", "ებმა", "მა", "ების", "ის",
    "ებს", "ები", "ებო", "ებ", "ს", "ი", "ო",
}, key=len, reverse=True)


def stem(word: str) -> str:
    """Strip one Georgian ending (case marker / postposition), keeping at least 3 letters."""
    for s in SUFFIXES:
        if word.endswith(s) and len(word) - len(s) >= 3:
            return word[: -len(s)]
    return word


def tokens(text: str, mode: str) -> list[str]:
    words = WORD.findall(text.lower())
    if mode == "stem":
        return [stem(w) for w in words]
    if mode == "stem2":  # also drop a final ა/ე: nouns lose it before endings ("ხელშეკრულება" / "ხელშეკრულებით")
        return [s[:-1] if len(s) >= 4 and s[-1] in "აე" else s for s in (stem(w) for w in words)]
    if mode.startswith("prefix"):
        n = int(mode[6:])
        return [w[:n] for w in words]
    return words


class BM25:
    """Okapi BM25 over the chunks (header + text). `mode`: plain words, stripped endings, or word prefixes."""

    def __init__(self, mode: str = "plain", k1: float = 1.5, b: float = 0.75, header: bool = True):
        self.mode, self.k1, self.b, self.header = mode, k1, b, header
        self.name = f"bm25:{mode}" + ("" if header else ":no-header")
        self._index = None

    def _build(self, corpus):
        docs = [tokens((f"{c['header']}\n{c['text']}" if self.header else c["text"]), self.mode) for c in corpus]
        df, postings = Counter(), defaultdict(list)
        for i, d in enumerate(docs):
            tf = Counter(d)
            for t, n in tf.items():
                df[t] += 1
                postings[t].append((i, n))
        n_docs = len(docs)
        idf = {t: math.log(1 + (n_docs - n + 0.5) / (n + 0.5)) for t, n in df.items()}
        lens = np.array([len(d) for d in docs], dtype=np.float32)
        self._index = (postings, idf, lens, lens.mean())

    def search(self, corpus, queries):
        if self._index is None:
            self._build(corpus)
        postings, idf, lens, avg = self._index
        out = []
        for q in queries:
            scores = np.zeros(len(lens), dtype=np.float32)
            for t in set(tokens(q, self.mode)):
                for i, n in postings.get(t, ()):
                    scores[i] += idf[t] * n * (self.k1 + 1) / (n + self.k1 * (1 - self.b + self.b * lens[i] / avg))
            idx = np.argsort(-scores)[:TOP]
            out.append([(int(i), float(scores[i])) for i in idx if scores[i] > 0])
        return out


# --- combinations ------------------------------------------------------------------------------------

class Hybrid:
    """Reciprocal rank fusion of two rankings: score = sum of 1 / (k + rank)."""

    def __init__(self, a, b, k: int = 60):
        self.a, self.b, self.k = a, b, k
        self.name = f"hybrid({a.name}+{b.name},k={k})"

    def search(self, corpus, queries):
        out = []
        for ra, rb in zip(self.a.search(corpus, queries), self.b.search(corpus, queries)):
            fused = defaultdict(float)
            for ranking in (ra, rb):
                for rank, (i, _) in enumerate(ranking, 1):
                    fused[i] += 1 / (self.k + rank)
            out.append(sorted(fused.items(), key=lambda x: -x[1])[:TOP])
        return out


class Rerank:
    """Re-score the base method's top `n` chunks with a cross-encoder (reads question and chunk together)."""

    def __init__(self, base, model: str = "BAAI/bge-reranker-v2-m3", n: int = 30):
        self.base, self.model_name, self.n = base, model, n
        self.name = f"rerank({base.name},{model.split('/')[-1]},top{n})"
        self._model = None

    def search(self, corpus, queries):
        from sentence_transformers import CrossEncoder
        if self._model is None:
            self._model = CrossEncoder(self.model_name, device=_device(), max_length=512)
        out = []
        for q, ranking in zip(queries, self.base.search(corpus, queries)):
            head = ranking[: self.n]
            pairs = [(q, f"{corpus[i]['header']}\n{corpus[i]['text']}") for i, _ in head]
            scores = self._model.predict(pairs, batch_size=16, show_progress_bar=False)
            reranked = sorted(zip([i for i, _ in head], map(float, scores)), key=lambda x: -x[1])
            out.append(reranked + ranking[self.n:])
        return out
