// Stage 4 benchmark: the site's full pipeline (Pinecone search → Haiku rerank → Haiku answer), with the same code
// as api/ask.js. Saves each answer with the article texts it was given, for the checks in
// src/legal_ai/answer_eval.py.
//   PINECONE_API_KEY=… LEGAL_AI_ANTHROPIC_API_KEY=… node answer_eval.mjs <in.json> <out.json> <rerank-cache.json> [model] [thinking] [prompt.md] [retell|quotes]
// in.json: [{id, question, rewrite}]. Rerank answers come from the stage-3 cache when the candidates match.
import { pipeline } from "@huggingface/transformers";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { searchFused, byArticle, cleanVector, fetchChunks, todayYmd } from "../../web/api/_search.js";
import { rerank, RERANK_N, makeClient } from "../../web/api/_rerank.js";
import { answer, answerQuotes, quotesText, articleTexts, ANSWER_N } from "../../web/api/_answer.js";

const [inp, out, cachePath, model, thinking, promptPath, mode = "retell"] = process.argv.slice(2);
const system = promptPath ? readFileSync(promptPath, "utf8") : undefined;
const meta = JSON.parse(readFileSync(new URL("../../web/data/meta.json", import.meta.url)));
const extract = await pipeline("feature-extraction", meta.model, { dtype: "q8" });
const embed = async (t) => cleanVector(Array.from((await extract(t, { pooling: "mean", normalize: true })).data));
const client = makeClient(process.env.LEGAL_AI_ANTHROPIC_API_KEY, 60000, 3);
const cache = existsSync(cachePath) ? JSON.parse(readFileSync(cachePath, "utf8")) : {};
const items = JSON.parse(readFileSync(inp, "utf8"));
const today = todayYmd();
const results = [];
let done = 0;

async function one(it) {
  const { question: q, rewrite: rw } = it;
  const order = await searchFused({ q, qvec: await embed(q), rw, rwvec: await embed(rw), today });
  const groups = byArticle(order, Infinity);
  const ids = order.slice(0, RERANK_N).map((x) => x.id);
  const byId = await fetchChunks(ids);
  const chunks = ids.map((id) => byId[id]).filter(Boolean);
  const cands = [...new Set(chunks.map((c) => c.article_id))];
  let r = cache[q];
  if (!r || r.error || JSON.stringify(r.candidates) !== JSON.stringify(cands)) {
    const got = await rerank(client, q, chunks);
    r = { candidates: cands, chosen: got.chosen || null, raw: got.raw || null, error: got.error || null, usage: got.usage || null };
    cache[q] = r;
  }
  const first = r.chosen ? [...r.chosen, ...cands.filter((a) => !r.chosen.includes(a))] : cands;
  const ranking = [...first, ...groups.map((g) => g.article).filter((a) => !first.includes(a))];
  const arts = await articleTexts(ranking.slice(0, ANSWER_N), new Map(groups.map((g) => [g.article, g.chunks])), today);
  const t0 = Date.now();
  if (mode === "quotes") {
    const a = await answerQuotes(client, q, arts, { model, thinking, system });
    const text = a.error ? null : quotesText(a);
    results.push({ ...it, ranking: ranking.slice(0, 10), rerank_error: r.error, articles: arts,
                   answer: text, raw: a.raw ? JSON.stringify(a.raw) : null, parts: a.parts || [], coverage: a.coverage || null,
                   dropped: a.dropped || [], error: a.error || null, usage: a.usage || null, ms: Date.now() - t0 });
  } else {
    const a = await answer(client, q, arts, () => {}, { model, thinking, system });
    results.push({ ...it, ranking: ranking.slice(0, 10), rerank_error: r.error, articles: arts,
                   answer: a.text || null, raw: a.raw || null, error: a.error || null, usage: a.usage || null, ms: Date.now() - t0 });
  }
  if (++done % 10 === 0) console.error(`${done}/${items.length}`);
}
// 2 at a time: rerank calls send ~40k tokens each and the account allows 500k input tokens per minute
for (let i = 0; i < items.length; i += 2) await Promise.all(items.slice(i, i + 2).map(one));
writeFileSync(cachePath, JSON.stringify(cache, null, 1));
writeFileSync(out, JSON.stringify(results, null, 1));
