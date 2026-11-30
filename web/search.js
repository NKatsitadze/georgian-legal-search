// Search engine of the site, shared by the browser and the Node parity check (experiments/apppath/parity.mjs).
// Mirrors the Python benchmark code (src/legal_ai/retrieval.py): dense search over 8-bit chunk vectors,
// BM25 over word prefixes (first 6 letters), each cut to its top 100, fused with reciprocal rank fusion (k=60).

export const TOP = 100;
const WORD = /[ა-ჰ]+|[a-z]+|\d+/g;

export function tokens(text, n = 6) {
  return (text.toLowerCase().match(WORD) || []).map((w) => w.slice(0, n));
}

export class BM25 {
  constructor(docs, k1 = 1.5, b = 0.75) {
    this.k1 = k1; this.b = b;
    const df = new Map();
    this.postings = new Map();
    this.lens = new Float32Array(docs.length);
    docs.forEach((doc, i) => {
      const toks = tokens(doc);
      this.lens[i] = toks.length;
      const tf = new Map();
      for (const t of toks) tf.set(t, (tf.get(t) || 0) + 1);
      for (const [t, n] of tf) {
        df.set(t, (df.get(t) || 0) + 1);
        if (!this.postings.has(t)) this.postings.set(t, []);
        this.postings.get(t).push(i, n);
      }
    });
    const N = docs.length;
    this.idf = new Map();
    for (const [t, n] of df) this.idf.set(t, Math.log(1 + (N - n + 0.5) / (n + 0.5)));
    this.avg = this.lens.reduce((a, x) => a + x, 0) / N;
  }

  search(query) {
    const scores = new Float32Array(this.lens.length);
    for (const t of new Set(tokens(query))) {
      const p = this.postings.get(t);
      if (!p) continue;
      const idf = this.idf.get(t);
      for (let j = 0; j < p.length; j += 2) {
        const i = p[j], n = p[j + 1];
        scores[i] += idf * n * (this.k1 + 1) / (n + this.k1 * (1 - this.b + this.b * this.lens[i] / this.avg));
      }
    }
    return topK(scores, TOP).filter((i) => scores[i] > 0);
  }
}

export function denseSearch(q, vectors, scales, dims) {
  const n = scales.length, scores = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    let s = 0;
    const off = i * dims;
    for (let d = 0; d < dims; d++) s += q[d] * vectors[off + d];
    scores[i] = s * scales[i];
  }
  return topK(scores, TOP);
}

function topK(scores, k) {
  return Array.from(scores.keys()).sort((a, b) => scores[b] - scores[a] || a - b).slice(0, k);
}

export function fuse(rankings, k = 60) {
  const fused = new Map();
  for (const r of rankings) r.forEach((i, rank) => fused.set(i, (fused.get(i) || 0) + 1 / (k + rank + 1)));
  return [...fused.entries()].sort((a, b) => b[1] - a[1] || a[0] - b[0]).map(([i]) => i);
}

// Chunks -> articles in order of their best chunk: [{article, chunks: [chunk indices]}].
export function byArticle(chunkOrder, chunks, limit) {
  const out = [], seen = new Map();
  for (const i of chunkOrder) {
    const a = chunks[i][0];
    if (!seen.has(a)) {
      if (out.length >= limit) continue;
      seen.set(a, out.length);
      out.push({ article: a, chunks: [i] });
    } else out[seen.get(a)].chunks.push(i);
  }
  return out;
}
