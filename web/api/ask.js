// Search (Vercel function): the page sends the question, its AI rewrite and both embeddings (computed in the
// browser by the e5 model); this searches Pinecone and streams the result as NDJSON events, one per line:
//   {"type":"results","items":[…]}   top articles, each with its best-matching chunk
//   {"type":"error","error":"…"}      search unavailable (Pinecone down or its free monthly limit reached)
// Article texts always come from Pinecone, never from the request. Questions are never logged or stored.
import { guard, limiter, question } from "./_guard.js";
import { searchFused, byArticle, fetchChunks, cleanVector, displayStatus, todayYmd } from "./_search.js";

const SHOW = 10; // articles shown
const isLimited = limiter(30);

function send(res, event) { res.write(JSON.stringify(event) + "\n"); }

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
  try {
    const order = await searchFused({ q, qvec, rw: rwvec ? rw : null, rwvec, today });
    const top = byArticle(order, SHOW);
    const chunks = await fetchChunks(top.map((a) => a.chunks[0]));
    const items = top.map((a) => chunks[a.chunks[0]]).filter(Boolean).map((c) => ({
      article: c.article_id, law: c.law_id, header: c.header, text: c.text,
      status: displayStatus(c, today), from: c.effective_from || null,
    }));
    send(res, { type: "results", items });
  } catch (e) {
    send(res, { type: "error", error: "search unavailable" });
  }
  res.end();
}
