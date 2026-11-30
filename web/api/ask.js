// Search (Vercel function): the page sends the question, its AI rewrite and both embeddings (computed in the
// browser by the e5 model); this searches Pinecone and streams NDJSON events, one per line:
//   {"type":"results","items":[…]}    top articles from the fused search (fast)
//   {"type":"reranked","items":[…]}   the same search reordered by Claude Haiku (stage 3; a few seconds later)
//   {"type":"error","error":"…"}       search unavailable (Pinecone down or its free monthly limit reached)
// No "reranked" event means the reranker failed or was rate-limited; the fused order stands.
// Article texts always come from Pinecone, never from the request. Questions are never logged or stored.
import { guard, limiter, question } from "./_guard.js";
import { searchFused, byArticle, fetchChunks, cleanVector, displayStatus, todayYmd } from "./_search.js";
import { rerank, makeClient, RERANK_N } from "./_rerank.js";

const SHOW = 10; // articles shown
const isLimited = limiter(30);
// No retries: a rate-limited or slow reranker should fall back to the fused order at once.
const claude = process.env.LEGAL_AI_ANTHROPIC_API_KEY ? makeClient(process.env.LEGAL_AI_ANTHROPIC_API_KEY, 15000, 0) : null;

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
  let order, chunks, best;
  try {
    order = await searchFused({ q, qvec, rw: rwvec ? rw : null, rwvec, today });
    const groups = byArticle(order, Infinity);
    best = new Map(groups.map((g) => [g.article, g.chunks[0]])); // each article's best-matching chunk
    const top = groups.slice(0, SHOW).map((g) => g.article);
    const cand = order.slice(0, RERANK_N).map((x) => x.id);
    chunks = await fetchChunks([...new Set([...cand, ...top.map((a) => best.get(a))])]);
    send(res, { type: "results", items: items(top, best, chunks, today) });
  } catch (e) {
    send(res, { type: "error", error: "search unavailable" });
    return res.end();
  }
  if (claude) {
    const cands = order.slice(0, RERANK_N).map((x) => chunks[x.id]).filter(Boolean);
    const r = await rerank(claude, q, cands);
    if (r.order) {
      const rest = [...best.keys()].filter((a) => !r.order.includes(a)); // articles beyond the candidates
      const articles = [...r.order, ...rest].slice(0, SHOW);
      const missing = articles.map((a) => best.get(a)).filter((id) => !chunks[id]);
      if (missing.length) Object.assign(chunks, await fetchChunks(missing).catch(() => ({})));
      send(res, { type: "reranked", items: items(articles, best, chunks, today), chosen: r.chosen.length });
    }
  }
  res.end();
}
