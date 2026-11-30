// Turns an everyday question into the legal wording the articles use, with Claude Haiku. The page then searches
// with both (api/ask.js). The key stays on the server (Vercel env var LEGAL_AI_ANTHROPIC_API_KEY).
// Questions are never logged or stored here.
import Anthropic from "@anthropic-ai/sdk";
import { PROMPT } from "./_prompt.js";
import { guard, limiter, question } from "./_guard.js";

const MODEL = "claude-haiku-5-5";
const isLimited = limiter(30);
const client = new Anthropic({ apiKey: process.env.LEGAL_AI_ANTHROPIC_API_KEY, timeout: 8000, maxRetries: 1 });

export default async function handler(req, res) {
  if (!guard(req, res, isLimited)) return;
  const q = question(req.body?.q);
  if (!q) return res.status(400).json({ error: "bad question" });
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
    // Out of credit or rate-limited upstream: the page searches with the question alone.
    return res.status(502).json({ error: status ? `upstream ${status}` : "upstream unavailable" });
  }
}
