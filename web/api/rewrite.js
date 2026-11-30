// The site's only server code (a Vercel function): turns an everyday question into the legal wording the
// articles use, with Claude Haiku. The page then searches with both (see app.js). The key stays on the server
// (Vercel env var LEGAL_AI_ANTHROPIC_API_KEY). Questions are never logged or stored here.
// Spending is capped by the prepaid API credit (auto-reload off); this file adds per-visitor limits.
import Anthropic from "@anthropic-ai/sdk";
import { PROMPT } from "./_prompt.js";

const MODEL = "claude-haiku-5-5";
const MAX_CHARS = 500;
const LIMIT = { count: 30, windowMs: 10 * 60 * 1000 }; // per visitor IP, per function instance (best effort)
const ALLOWED_HOSTS = ["georgian-legal-ai-web.vercel.app", "localhost"];

const client = new Anthropic({ apiKey: process.env.LEGAL_AI_ANTHROPIC_API_KEY, timeout: 8000, maxRetries: 1 });
const seen = new Map();

function limited(ip) {
  const now = Date.now();
  const recent = (seen.get(ip) || []).filter((t) => now - t < LIMIT.windowMs);
  recent.push(now);
  seen.set(ip, recent);
  if (seen.size > 5000) seen.clear();
  return recent.length > LIMIT.count;
}

function allowedOrigin(origin) {
  try { return ALLOWED_HOSTS.includes(new URL(origin).hostname); } catch { return false; }
}

export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  if (!allowedOrigin(req.headers.origin || "")) return res.status(403).json({ error: "forbidden" });
  const ip = String(req.headers["x-forwarded-for"] || req.socket?.remoteAddress || "").split(",")[0].trim();
  if (limited(ip)) return res.status(429).json({ error: "too many requests" });
  const q = typeof req.body?.q === "string" ? req.body.q.trim() : "";
  if (!q || q.length > MAX_CHARS || !/[ა-ჰ]/.test(q)) return res.status(400).json({ error: "bad question" });
  if (!process.env.LEGAL_AI_ANTHROPIC_API_KEY) return res.status(503).json({ error: "not configured" });
  try {
    const m = await client.messages.create({
      model: MODEL,
      max_tokens: 1024,
      thinking: { type: "disabled" }, // a short rewrite needs no reasoning; faster, and all tokens go to the answer
      system: PROMPT,
      messages: [{ role: "user", content: q }],
    });
    if (m.stop_reason !== "end_turn") return res.status(502).json({ error: `stopped: ${m.stop_reason}` });
    const text = m.content.filter((b) => b.type === "text").map((b) => b.text).join("").trim().slice(0, 600);
    if (!text) return res.status(502).json({ error: "empty" });
    return res.status(200).json({ rewrite: text });
  } catch (e) {
    const status = e instanceof Anthropic.APIError ? e.status : undefined;
    // Out of credit or rate-limited upstream: the page falls back to the free search.
    return res.status(502).json({ error: status ? `upstream ${status}` : "upstream unavailable" });
  }
}
