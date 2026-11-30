// Rankings from the Pinecone search (web/api/_search.js), for src/legal_ai/pinecone_eval.py.
//   PINECONE_API_KEY=… node pinecone_eval.mjs <in.json: {question: rewrite}> <out.json>
// Questions are embedded with the site's browser model (e5-lite, 8-bit), exactly as the page will send them.
// Variants: original question only, and both (rewrite lists counted twice), the site's method.
import { pipeline } from "@huggingface/transformers";
import { readFileSync, writeFileSync } from "node:fs";
import { searchFused, byArticle, cleanVector } from "../../web/api/_search.js";

const [inp, out] = process.argv.slice(2);
const meta = JSON.parse(readFileSync(new URL("../../web/data/meta.json", import.meta.url)));
const extract = await pipeline("feature-extraction", meta.model, { dtype: "q8" });
const embed = async (t) => cleanVector(Array.from((await extract(t, { pooling: "mean", normalize: true })).data));

const pairs = JSON.parse(readFileSync(inp, "utf8"));
const res = { original: {}, both_rw2x: {} };
const top = (order) => byArticle(order, 20).map((x) => x.article);
let n = 0;
for (const [q, rw] of Object.entries(pairs)) {
  const qvec = await embed(q), rwvec = await embed(rw);
  res.original[q] = top(await searchFused({ q, qvec }));
  res.both_rw2x[q] = top(await searchFused({ q, qvec, rw, rwvec }));
  if (++n % 20 === 0) console.error(`${n}/${Object.keys(pairs).length}`);
}
writeFileSync(out, JSON.stringify(res));
