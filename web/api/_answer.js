// Stage 4: Claude Haiku writes a short answer from the top articles, citing them as [1]…[5]
// (prompts/answer.md). Used by api/ask.js and the benchmark (experiments/apppath/answer_eval.mjs).
import { ANSWER_PROMPT, QUOTES_PROMPT } from "./_prompt.js";
import { fetchByFilter, dateFilter, displayStatus } from "./_search.js";

export const ANSWER_MODEL = "claude-haiku-5-5";
export const ANSWER_N = 5;       // articles given to the model
const MAX_CHARS = 8000;          // per article; longer ones keep their best-matching parts

// Full texts of the given articles (all their current chunks, in article order). `ranked` gives each article's
// chunk IDs in search order, so an over-long article keeps its best-matching chunks first.
export async function articleTexts(articleIds, ranked, today) {
  const docs = await fetchByFilter({ $and: [{ article_id: { $in: articleIds } }, dateFilter(today)] });
  const out = [];
  for (const aid of articleIds) {
    const mine = docs.filter((d) => d.article_id === aid);
    if (!mine.length) continue;
    const pos = (id) => { const m = id.match(/#(\d+)$/); return (id.includes("~pending") ? 1e6 : 0) + (m ? Number(m[1]) : 0); };
    mine.sort((a, b) => pos(a.id) - pos(b.id));
    let keep = mine;
    if (mine.reduce((n, d) => n + d.text.length, 0) > MAX_CHARS) {
      const pref = ranked.get(aid) || [];
      const order = [...pref.map((id) => mine.find((d) => d.id === id)).filter(Boolean), ...mine];
      const picked = new Set();
      let n = 0;
      for (const d of order) { if (!picked.has(d) && n + d.text.length <= MAX_CHARS) { picked.add(d); n += d.text.length; } }
      keep = mine.filter((d) => picked.has(d));
    }
    const head = mine[0].header;
    const parts = keep.map((d) => {
      const st = displayStatus(d, today);
      const label = st === "pending" ? `[მომავალი რედაქცია, ძალაში შედის ${d.effective_from || "მითითებული თარიღიდან"}] `
        : st === "in_force_new" ? `[ახალი რედაქცია, მოქმედებს ${d.effective_from}-დან] ` : st === "repealed" ? "[ამოღებულია] " : "";
      return label + d.text;
    });
    out.push({ article: aid, header: head, text: parts.join("\n") + (keep.length < mine.length ? "\n(ნაწყვეტი)" : "") });
  }
  return out;
}

export function answerMessage(q, arts) {
  return [`Question: ${q}`, "", "Articles:", ...arts.map((a, i) => `[${i + 1}] ${a.header}\n${a.text}`)].join("\n\n");
}

// Keep only citations of given articles: [7] when 5 were given is removed.
export function cleanCitations(text, n) {
  return text.replace(/\[(\d+)\]/g, (m, d) => (Number(d) >= 1 && Number(d) <= n ? m : "")).replace(/ +([.,;:])/g, "$1");
}

// Streams the answer through onText(delta); returns {text, cites, usage} or {error}.
// opts.model / opts.thinking / opts.system: experiment variants (Haiku "disabled"|"adaptive"; Sonnet 5.5
// "between_tools" = off; a different system prompt).
export async function answer(client, q, arts, onText = () => {}, opts = {}) {
  if (!arts.length) return { error: "no articles" };
  const thinking = opts.thinking || "disabled";
  try {
    const stream = client.messages.stream({
      model: opts.model || ANSWER_MODEL,
      max_tokens: thinking === "adaptive" ? 8000 : 1500,
      thinking: { type: thinking },
      system: opts.system || ANSWER_PROMPT,
      messages: [{ role: "user", content: answerMessage(q, arts) }],
    });
    stream.on("text", (d) => onText(d));
    const m = await stream.finalMessage();
    if (m.stop_reason !== "end_turn") return { error: `stopped: ${m.stop_reason}`, usage: m.usage };
    const raw = m.content.filter((b) => b.type === "text").map((b) => b.text).join("").trim();
    if (!raw) return { error: "empty", usage: m.usage };
    const text = cleanCitations(raw, arts.length);
    const cites = Object.fromEntries(arts.map((a, i) => [i + 1, a.article]));
    return { text, raw, cites, usage: m.usage };
  } catch (e) {
    return { error: `api: ${e.status || e.name}` };
  }
}

// --- Quote-based answer (stage 4, second design): the model picks exact sentences from the articles instead of
// retelling them (prompts/answer_quotes.md); code checks every quote word for word, so a condition cannot be
// reversed and a number cannot change.
const QUOTE_SCHEMA = {
  type: "object",
  properties: {
    quotes: { type: "array", items: { type: "object", properties: {
      article: { type: "integer" }, label: { type: "string" }, quote: { type: "string" } },
      required: ["article", "label", "quote"], additionalProperties: false } },
    coverage: { type: "string", enum: ["answers", "partly", "none"] },
    missing: { type: "string" },
  },
  required: ["quotes", "coverage", "missing"],
  additionalProperties: false,
};

const squash = (t) => t.replace(/[ \t ]+/g, " ").trim();
// Typography only, never meaning: dash and quote-mark variants, and spaces inside numbers ("5 000" = "5000").
const typo = (t) => squash(t).replace(/[−–—‒]/g, "-").replace(/[„“”«»"]/g, '"').replace(/(\d) (?=\d{3}\b)/g, "$1");
const PARA_MARK = /^(\d+[¹²³⁴⁵⁶⁷⁸⁹⁰]*\s*[.)]|[ა-ჰ]\)|\([ა-ჰ0-9]+\))$/;

// A quote must be a word-for-word part of the article (line breaks count as spaces: one legal sentence is often
// split over two lines, "…რეალიზაცია, –" / "გამოიწვევს დაჯარიმებას …"). It must start at a line start (after a
// paragraph mark like "1." or "ა)") or after a sentence end, and end at a line end or with . ; :
// typo() with a map back to the original characters, so a matched quote is shown exactly as the law writes it.
function typoMap(s) {
  let text = "";
  const map = [];
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (c === " " && /\d/.test(s[i - 1] || "") && /^\d{3}(\D|$)/.test(s.slice(i + 1, i + 5))) continue;
    text += /[−–—‒]/.test(c) ? "-" : /[„“”«»"]/.test(c) ? '"' : c;
    map.push(i);
  }
  return { text, map };
}

export function checkQuote(articleText, quote) {
  const q = typo(quote.replace(/\s+/g, " ")).replace(/^"|"$/g, "").trim();
  if (q.length < 15) return { ok: false, reason: "too short" };
  if (q.length > 1500) return { ok: false, reason: "too long" };
  const lines = articleText.split("\n").map(squash);
  const orig = lines.join(" ");
  const { text: flat, map } = typoMap(orig);
  const starts = new Set(), ends = new Set();
  let pos = 0;
  for (const l of lines) { starts.add(pos); ends.add(pos + l.length); pos += l.length + 1; } // in `orig` positions
  const at = (k) => map[k] ?? orig.length; // typo position -> original position
  let i = flat.indexOf(q);
  while (i >= 0) {
    const oi = at(i), oe = at(i + q.length - 1) + 1;
    let ls = oi;
    while (ls > 0 && !starts.has(ls)) ls--; // start of the line the quote begins in
    const before = orig.slice(ls, oi).trim();
    const startOk = !before || PARA_MARK.test(before) || /[.;:]$/.test(before) || /^\[[^\]]*\]$/.test(before);
    const endOk = ends.has(oe) || /[.;:]$/.test(q);
    if (startOk && endOk) return { ok: true, quote: orig.slice(oi, oe) };
    i = flat.indexOf(q, i + 1);
  }
  return { ok: false, reason: flat.includes(q.slice(0, 40)) ? "not a whole sentence" : "not in the article" };
}

// Fixed wording: the model's own "what is missing" sentence was the one place where errors remained.
const MISSING = {
  none: "მოძიებული მუხლები ამ კითხვაზე პირდაპირ პასუხს არ შეიცავს.",
  partly: "მოძიებული მუხლები კითხვის მხოლოდ ნაწილს პასუხობს.",
};

// Returns {parts:[{n, article, label, quote}], coverage, missing, dropped:[reasons], usage} or {error}.
export async function answerQuotes(client, q, arts, opts = {}) {
  if (!arts.length) return { error: "no articles" };
  let m;
  try {
    m = await client.messages.create({
      model: opts.model || ANSWER_MODEL,
      max_tokens: 3000,
      thinking: { type: opts.thinking || "disabled" },
      system: opts.system || QUOTES_PROMPT,
      messages: [{ role: "user", content: answerMessage(q, arts) }],
      output_config: { format: { type: "json_schema", schema: QUOTE_SCHEMA } },
    });
  } catch (e) {
    return { error: `api: ${e.status || e.name}` };
  }
  if (m.stop_reason !== "end_turn") return { error: `stopped: ${m.stop_reason}`, usage: m.usage };
  let out;
  try { out = JSON.parse(m.content.filter((b) => b.type === "text").map((b) => b.text).join("")); }
  catch { return { error: "bad json", usage: m.usage }; }
  const parts = [], dropped = [];
  for (const x of out.quotes || []) {
    const a = arts[x.article - 1];
    if (!a) { dropped.push("bad article number"); continue; }
    const label = squash(String(x.label || ""));
    if (/\d/.test(label) || label.split(" ").length > 10) { dropped.push("label with numbers or too long"); continue; }
    const c = checkQuote(a.text, String(x.quote || ""));
    if (!c.ok) { dropped.push(c.reason); continue; }
    parts.push({ n: x.article, article: a.article, label, quote: c.quote });
  }
  const coverage = parts.length ? out.coverage : "none";
  const missing = MISSING[coverage] || "";
  return { parts, coverage, missing, dropped, raw: out, usage: m.usage };
}

// The quote answer as plain text (for the judge and for logs): "missing" first, then "label [n]: «quote»".
export function quotesText(a) {
  const lines = [];
  if (a.missing) lines.push(a.missing);
  for (const p of a.parts) lines.push(`${p.label} [${p.n}]: «${p.quote}»`);
  return lines.join("\n");
}
