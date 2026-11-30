// RETIRED 2026-11-30: measures the old in-browser search (web/search.js + web/data/chunks.json, vectors.i8),
// removed when search moved to Pinecone. Runs only on a checkout from before that change.
// End-to-end check of the site's search: the real web/search.js + web/data files + the lite model through
// Transformers.js. Writes each question's top-20 article ranking for Python to score (legal_ai.apppath --site).
//   node parity.mjs <questions.json: array of strings> <out.json>
import { pipeline } from "@huggingface/transformers";
import { readFileSync, writeFileSync } from "node:fs";
import { BM25, denseSearch, fuse, byArticle } from "../../web/search.js";

const [inp, out] = process.argv.slice(2);
const data = new URL("../../web/data/", import.meta.url);
const meta = JSON.parse(readFileSync(new URL("meta.json", data)));
const chunks = JSON.parse(readFileSync(new URL("chunks.json", data)));
const vectors = new Int8Array(readFileSync(new URL("vectors.i8", data)).buffer.slice(0));
const sbuf = readFileSync(new URL("scales.f32", data));
const scales = new Float32Array(sbuf.buffer, sbuf.byteOffset, sbuf.length / 4);
const bm25 = new BM25(chunks.map((c) => `${c[1]}\n${c[2]}`));
const extract = await pipeline("feature-extraction", meta.model, { dtype: "q8" });
const questions = JSON.parse(readFileSync(inp, "utf8"));
const result = {};
const t0 = Date.now();
for (const q of questions) {
  const v = (await extract(q, { pooling: "mean", normalize: true })).data;
  const order = fuse([denseSearch(v, vectors, scales, meta.dims), bm25.search(q)]);
  result[q] = byArticle(order, chunks, 20).map((r) => r.article);
}
writeFileSync(out, JSON.stringify(result));
console.error(`${questions.length} questions, ${((Date.now() - t0) / questions.length).toFixed(0)} ms per search`);
