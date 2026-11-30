// Search (Vercel function): the page sends the question, its AI rewrite and both embeddings (computed in the
// browser by the e5 model); this searches Pinecone and streams NDJSON events, one per line:
//   {"type":"results","items":[…]}    top articles from the fused search (fast)
//   {"type":"reranked","items":[…]}   the same search reordered by Claude Haiku (stage 3; a few seconds later)
//   {"type":"answer","coverage":"answers|partly|none","missing":"…","parts":[{n,article,title,label,quote}]}
//                                      stage 4: exact quotes from the top articles, each checked word for word
//   {"type":"answer_error"}            no answer this time; the articles stand on their own
//   {"type":"error","error":"…"}       search unavailable (Pinecone down or its free monthly limit reached)
// No "reranked" event means the reranker failed or was rate-limited; the fused order stands.
// Article texts always come from Pinecone, never from the request. Questions are never logged or stored.
import { guard, limiter, question } from "./_guard.js";
import { searchFused, byArticle, fetchChunks, cleanVector, displayStatus, todayYmd } from "./_search.js";
import { rerank, makeClient, RERANK_N } from "./_rerank.js";
import { answerQuotes, articleTexts, ANSWER_N } from "./_answer.js";

const SHOW = 10; // articles shown
const isLimited = limiter(30);
// No retries: a rate-limited or slow reranker should fall back to the fused order at once.
const KEY = process.env.LEGAL_AI_ANTHROPIC_API_KEY;
const claude = KEY ? makeClient(KEY, 10000, 0) : null;
const writer = KEY ? makeClient(KEY, 15000, 0) : null; // the quote answer takes ~3-5 s

function send(res, event) { res.write(JSON.stringify(event) + "\n"); }

function items(articles, best, chunks, today) {
  return articles.map((a) => chunks[best.get(a)]).filter(Boolean).slice(0, SHOW).map((c) => ({
    article: c.article_id, law: c.law_id, header: c.header, text: c.text,
    status: displayStatus(c, today), from: c.effective_from || null,
  }));
}

export default async function handler(req, res) {
  if (!guard(req, res, isLimited)) return;
  const b = req.body || {};
  const q = question(b.q);
  const qvec = cleanVector(b.qvec);
  if (!q || !qvec) return res.status(400).json({ error: "bad request" });
  const rw = typeof b.rw === "string" && b.rw.trim() && b.rw.length <= 600 ? b.rw.trim() : null;
  const rwvec = rw ? cleanVector(b.rwvec) : null;
  if (!process.env.PINECONE_API_KEY) return res.status(503).json({ error: "not configured" });

  res.setHeader("Content-Type", "application/x-ndjson; charset=utf-8");
  res.status(200);
  const today = todayYmd();
  let order, chunks, best, groups;
  try {
    order = await searchFused({ q, qvec, rw: rwvec ? rw : null, rwvec, today });
    groups = byArticle(order, Infinity);
    best = new Map(groups.map((g) => [g.article, g.chunks[0]])); // each article's best-matching chunk
    const top = groups.slice(0, SHOW).map((g) => g.article);
    const cand = order.slice(0, RERANK_N).map((x) => x.id);
    chunks = await fetchChunks([...new Set([...cand, ...top.map((a) => best.get(a))])]);
    send(res, { type: "results", items: items(top, best, chunks, today) });
  } catch (e) {
    send(res, { type: "error", error: "search unavailable" });
    return res.end();
  }
  let ranking = [...best.keys()]; // article order: fused, or Claude's after reranking
  if (claude) {
    const cands = order.slice(0, RERANK_N).map((x) => chunks[x.id]).filter(Boolean);
    const r = await rerank(claude, q, cands);
    if (r.order) {
      const rest = ranking.filter((a) => !r.order.includes(a)); // articles beyond the candidates
      ranking = [...r.order, ...rest];
      const articles = ranking.slice(0, SHOW);
      const missing = articles.map((a) => best.get(a)).filter((id) => !chunks[id]);
      if (missing.length) Object.assign(chunks, await fetchChunks(missing).catch(() => ({})));
      send(res, { type: "reranked", items: items(articles, best, chunks, today), chosen: r.chosen.length });
    }
  }
  if (writer) {
    try {
      const chunkOrder = new Map(groups.map((g) => [g.article, g.chunks]));
      const arts = await articleTexts(ranking.slice(0, ANSWER_N), chunkOrder, today);
      const a = await answerQuotes(writer, q, arts);
      send(res, a.error ? { type: "answer_error" } : {
        type: "answer", coverage: a.coverage, missing: a.missing,
        parts: a.parts.map((x) => ({ n: x.n, article: x.article, title: arts[x.n - 1].header.split(" | ").pop(), label: x.label, quote: x.quote })),
      });
    } catch {
      send(res, { type: "answer_error" });
    }
  }
  res.end();
}
