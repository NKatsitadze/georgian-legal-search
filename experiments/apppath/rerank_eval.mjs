// Stage 3 benchmark: the site's Pinecone search, then Claude Haiku reranking its top 50 chunks (web/api/_rerank.js).
//   PINECONE_API_KEY=… LEGAL_AI_ANTHROPIC_API_KEY=… node rerank_eval.mjs <in.json> <out.json> <cache.json> <thinking>
// in.json: {question: rewrite} (cached rewrites, so the search part is identical to the baseline). Haiku's answers
// are cached per question in cache.json; a cached answer is reused only if the candidate list is unchanged.
import { pipeline } from "@huggingface/transformers";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { searchFused, byArticle, cleanVector, fetchChunks } from "../../web/api/_search.js";
import { rerank, RERANK_N, makeClient } from "../../web/api/_rerank.js";

const [inp, out, cachePath, thinking = "disabled"] = process.argv.slice(2);
const meta = JSON.parse(readFileSync(new URL("../../web/data/meta.json", import.meta.url)));
const extract = await pipeline("feature-extraction", meta.model, { dtype: "q8" });
const embed = async (t) => cleanVector(Array.from((await extract(t, { pooling: "mean", normalize: true })).data));
const client = makeClient(process.env.LEGAL_AI_ANTHROPIC_API_KEY, 60000);
const cache = existsSync(cachePath) ? JSON.parse(readFileSync(cachePath, "utf8")) : {};

const pairs = Object.entries(JSON.parse(readFileSync(inp, "utf8")));
const res = { baseline: {}, rerank: {} }, info = {};
let done = 0;
async function one([q, rw]) {
  const order = await searchFused({ q, qvec: await embed(q), rw, rwvec: await embed(rw) });
  res.baseline[q] = byArticle(order, 20).map((x) => x.article);
  const ids = order.slice(0, RERANK_N).map((x) => x.id);
  const byId = await fetchChunks(ids);
  const chunks = ids.map((id) => byId[id]).filter(Boolean);
  const cands = [...new Set(chunks.map((c) => c.article_id))];
  let r = cache[q];
  if (!r || r.error || JSON.stringify(r.candidates) !== JSON.stringify(cands)) { // failed calls are retried
    const t0 = Date.now();
    const got = await rerank(client, q, chunks, { thinking });
    r = { candidates: cands, chosen: got.chosen || null, raw: got.raw || null, error: got.error || null,
          usage: got.usage || null, ms: Date.now() - t0 };
    cache[q] = r;
  }
  const order2 = r.chosen ? [...r.chosen, ...cands.filter((a) => !r.chosen.includes(a))] : cands;
  // articles beyond the 50 candidates keep their fused order after them
  res.rerank[q] = [...order2, ...res.baseline[q].filter((a) => !order2.includes(a))].slice(0, 20);
  info[q] = { error: r.error, ms: r.ms, usage: r.usage, n_chosen: r.chosen ? r.chosen.length : null };
  if (++done % 10 === 0) { console.error(`${done}/${pairs.length}`); writeFileSync(cachePath, JSON.stringify(cache)); }
}
// 2 at a time: each call sends ~38k tokens and the account allows 500k input tokens per minute
for (let i = 0; i < pairs.length; i += 2) await Promise.all(pairs.slice(i, i + 2).map(one));
writeFileSync(cachePath, JSON.stringify(cache, null, 1));
writeFileSync(out, JSON.stringify({ ...res, info }));
