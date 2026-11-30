// RETIRED 2026-11-30: measures the old in-browser search (web/search.js + web/data/chunks.json, vectors.i8),
// removed when search moved to Pinecone. Runs only on a checkout from before that change.
// Rankings for the AI-rewrite experiment, computed with the site's own search code (web/search.js).
//   node rewrite_eval.mjs <in.json: {question: rewrite}> <out.json>
// Variants: original question only, rewrite only, both fused (RRF over the four lists), and both with the
// rewrite's lists counted twice.
import { pipeline } from "@huggingface/transformers";
import { readFileSync, writeFileSync } from "node:fs";
import { BM25, denseSearch, fuse, byArticle } from "../../web/search.js";

const [inp, out] = process.argv.slice(2);
const data = new URL("../../web/data/", import.meta.url);
const meta = JSON.parse(readFileSync(new URL("meta.json", data)));
const chunks = JSON.parse(readFileSync(new URL("chunks.json", data)));
const vectors = new Int8Array(readFileSync(new URL("vectors.i8", data)).buffer.slice(0));
const sb = readFileSync(new URL("scales.f32", data));
const scales = new Float32Array(sb.buffer, sb.byteOffset, sb.length / 4);
const bm25 = new BM25(chunks.map((c) => `${c[1]}\n${c[2]}`));
const extract = await pipeline("feature-extraction", meta.model, { dtype: "q8" });
const embed = async (t) => (await extract(t, { pooling: "mean", normalize: true })).data;
const lists = async (t) => [denseSearch(await embed(t), vectors, scales, meta.dims), bm25.search(t)];

const pairs = JSON.parse(readFileSync(inp, "utf8"));
const res = { original: {}, rewrite: {}, both: {}, both_rw2x: {} };
for (const [q, rw] of Object.entries(pairs)) {
  const a = await lists(q), b = await lists(rw);
  const top = (order) => byArticle(order, chunks, 20).map((x) => x.article);
  res.original[q] = top(fuse(a));
  res.rewrite[q] = top(fuse(b));
  res.both[q] = top(fuse([...a, ...b]));
  res.both_rw2x[q] = top(fuse([...a, ...b, ...b])); // rewrite lists count twice
}
writeFileSync(out, JSON.stringify(res));
