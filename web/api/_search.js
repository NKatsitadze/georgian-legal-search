// Search over Pinecone (server side; used by api/ask.js and the benchmark scripts in experiments/pinecone/).
// Same method as the measured site search: e5 vectors and BM25 (6-letter word prefixes) for the question and
// for its AI rewrite, top 100 chunks each, fused with reciprocal rank fusion (k=60), the rewrite's two lists
// counted twice. Records and the BM25 vocabulary come from src/legal_ai/pinecone_sync.py.
import { Pinecone } from "@pinecone-database/pinecone";
import BM25 from "./_bm25.json" with { type: "json" };

export const INDEX = "georgian-legal", NAMESPACE = "laws", TOP = 100, DIMS = 384;
const WORD = /[ა-ჰ]+|[a-z]+|\d+/g;
const FIELDS = ["article_id", "law_id", "header", "text", "status", "effective_from", "repeal_only"];

let ns = null;
function namespace() {
  if (!ns) {
    const key = process.env.PINECONE_API_KEY;
    if (!key) throw new Error("PINECONE_API_KEY is not set");
    ns = new Pinecone({ apiKey: key }).index({ name: INDEX, namespace: NAMESPACE });
  }
  return ns;
}

// Today's date in Georgia as YYYYMMDD: which law versions are in force is decided by the Georgian calendar.
export function todayYmd(now = new Date()) {
  return Number(new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Tbilisi" }).format(now).replaceAll("-", ""));
}

export function tokens(text) {
  return (text.toLowerCase().match(WORD) || []).map((w) => w.slice(0, 6));
}

// A question's sparse vector: each distinct known token with its idf (the chunks hold BM25's tf part).
export function querySparse(text) {
  const pairs = [...new Set(tokens(text))].map((t) => BM25.vocab[t]).filter((v) => v && v[1] > 0)
    .sort((a, b) => a[0] - b[0]);
  return { indices: pairs.map((p) => p[0]), values: pairs.map((p) => p[1]) };
}

// A vector from the browser: exactly DIMS finite numbers, re-normalized here.
export function cleanVector(v) {
  if (!Array.isArray(v) || v.length !== DIMS || !v.every((x) => typeof x === "number" && Number.isFinite(x))) return null;
  const n = Math.hypot(...v);
  return n > 0 ? v.map((x) => x / n) : null;
}

async function list(clause, filter) {
  const res = await namespace().documents.search({ scoreBy: [clause], topK: TOP, filter, includeFields: ["article_id"] });
  return res.matches.map((m) => ({ id: m._id, article: m.article_id }));
}

export function fuse(rankings, k = 60) {
  const fused = new Map();
  for (const r of rankings) r.forEach((x, rank) => {
    const cur = fused.get(x.id) || { ...x, score: 0 };
    cur.score += 1 / (k + rank + 1);
    fused.set(x.id, cur);
  });
  return [...fused.values()].sort((a, b) => b.score - a.score || (a.id < b.id ? -1 : 1));
}

// Fused chunks -> articles in order of their best chunk: [{article, chunks: [chunk ids]}].
export function byArticle(order, limit) {
  const out = [], seen = new Map();
  for (const x of order) {
    if (!seen.has(x.article)) {
      if (out.length >= limit) continue;
      seen.set(x.article, out.length);
      out.push({ article: x.article, chunks: [x.id] });
    } else out[seen.get(x.article)].chunks.push(x.id);
  }
  return out;
}

// The four (or two, without a rewrite) ranked chunk lists, fused. Vectors must already be clean.
// Only the texts in force or announced on `today`: replaced text and not-yet-due repeal notices are left out.
export function dateFilter(today) {
  return { $and: [{ hide_from: { $gt: today } }, { show_from: { $lte: today } }] };
}

export async function searchFused({ q, qvec, rw, rwvec, today = todayYmd() }) {
  const filter = dateFilter(today);
  const jobs = [list({ type: "dense_vector", field: "dense", values: qvec }, filter)];
  const qs = querySparse(q);
  if (qs.indices.length) jobs.push(list({ type: "sparse_vector", field: "bm25", sparseValues: qs }, filter));
  let nOwn = jobs.length;
  if (rw && rwvec) {
    jobs.push(list({ type: "dense_vector", field: "dense", values: rwvec }, filter));
    const rs = querySparse(rw);
    if (rs.indices.length) jobs.push(list({ type: "sparse_vector", field: "bm25", sparseValues: rs }, filter));
  }
  const lists = await Promise.all(jobs);
  const own = lists.slice(0, nOwn), legal = lists.slice(nOwn);
  return fuse([...own, ...legal, ...legal]); // rewrite lists count twice
}

// What a user sees for a chunk's status on a given day (same rule as webdata.build).
export function displayStatus(c, today = todayYmd()) {
  if (c.status !== "pending") return c.status;
  const due = c.effective_from && Number(c.effective_from.replaceAll("-", "")) <= today;
  return !due ? "pending" : c.repeal_only ? "repealed" : "in_force_new";
}

// Chunk texts and fields by ID (for display, reranking and the answer).
export async function fetchChunks(ids) {
  const out = {};
  for (let i = 0; i < ids.length; i += 100) {
    const res = await namespace().documents.fetch({ ids: ids.slice(i, i + 100), includeFields: FIELDS });
    for (const [id, d] of Object.entries(res.documents || {})) out[id] = { id, ...Object.fromEntries(FIELDS.map((f) => [f, d[f]])) };
  }
  return out;
}

// All chunks matching a filter (paged), with their fields.
export async function fetchByFilter(filter, max = 500) {
  const out = [];
  let token;
  do {
    const res = await namespace().documents.fetch({ filter, includeFields: FIELDS, limit: 100, ...(token ? { paginationToken: token } : {}) });
    for (const [id, d] of Object.entries(res.documents || {})) out.push({ id, ...Object.fromEntries(FIELDS.map((f) => [f, d[f]])) });
    token = res.pagination?.next;
  } while (token && out.length < max);
  return out;
}
