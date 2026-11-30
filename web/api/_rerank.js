// Claude Haiku as the reranker (stage 3): it reads the top fused chunks and returns the article IDs that answer
// the question, best first. Same prompt (prompts/rerank.md) and candidate format as the Phase 3 measurement
// (src/legal_ai/llmrerank.py). Used by api/ask.js and the benchmark (experiments/apppath/rerank_eval.mjs).
import Anthropic from "@anthropic-ai/sdk";
import { RERANK_PROMPT } from "./_prompt.js";

export const RERANK_MODEL = "claude-haiku-5-5";
export const RERANK_N = 50; // candidate chunks (Phase 3: 25 → 50 raised the ceiling and nDCG)
const MAX_IDS = 10;

export function makeClient(apiKey, timeout = 15000, maxRetries = 1) {
  return new Anthropic({ apiKey, timeout, maxRetries });
}
const SCHEMA = {
  type: "object",
  properties: { ranked: { type: "array", items: { type: "string" } } },
  required: ["ranked"],
  additionalProperties: false,
};

export function userMessage(q, chunks) {
  const lines = [`Question: ${q}`, "", "Candidates:"];
  chunks.forEach((c, k) => lines.push(`${k + 1}. [${c.article_id}] ${c.header}\n${c.text}`));
  return lines.join("\n\n");
}

// Claude's IDs first (only real candidates, each once, at most 10), then the other candidate articles in their
// fused order, as scored in Phase 3 (llmrerank.py). Returns null on any failure: callers keep the fused order.
export async function rerank(client, q, chunks, { thinking = "disabled" } = {}) {
  const articles = [...new Set(chunks.map((c) => c.article_id))];
  let m;
  try {
    m = await client.messages.create({
      model: RERANK_MODEL,
      max_tokens: 2048,
      thinking: { type: thinking },
      system: RERANK_PROMPT,
      messages: [{ role: "user", content: userMessage(q, chunks) }],
      output_config: { format: { type: "json_schema", schema: SCHEMA } },
    });
  } catch (e) {
    return { order: null, error: `api: ${e.status || e.name}` };
  }
  const usage = m.usage;
  if (m.stop_reason !== "end_turn") return { order: null, error: `stopped: ${m.stop_reason}`, usage };
  let picked;
  try {
    picked = JSON.parse(m.content.filter((b) => b.type === "text").map((b) => b.text).join("")).ranked;
  } catch {
    return { order: null, error: "bad json", usage };
  }
  if (!Array.isArray(picked)) return { order: null, error: "no list", usage };
  const known = new Set(articles);
  const chosen = [...new Set(picked.filter((a) => typeof a === "string" && known.has(a)))].slice(0, MAX_IDS);
  const order = [...chosen, ...articles.filter((a) => !chosen.includes(a))];
  return { order, chosen, raw: picked, usage };
}
