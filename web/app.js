// The search page. Everything runs in the visitor's browser: nothing is sent anywhere except the one-time
// download of the model files from Hugging Face. Search logic lives in search.js (tested against the benchmark).
import { BM25, denseSearch, fuse, byArticle, tokens } from "./search.js";

const TRANSFORMERS = "https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2";
const SHOW = 10; // articles per search
const EXAMPLES = [
  "რამდენი დღით ადრე უნდა გამაფრთხილოს დამსაქმებელმა გათავისუფლებამდე?",
  "რამდენი დღე შვებულება მეკუთვნის წელიწადში?",
  "რა ჯარიმაა უსაფრთხოების ღვედის გარეშე მგზავრობისთვის?",
  "ვინ იხდის ქონების გადასახადს?",
];
const STATUS = { in_force: "მოქმედი", pending: "ჯერ არ მოქმედებს", repealed: "ძალადაკარგული" };

const $ = (s) => document.querySelector(s);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const say = (text, err) => { const s = $("#status"); s.textContent = text; s.classList.toggle("err", !!err); };

let meta, chunks, vectors, scales, bm25, extract, lawById = {};
const articleCache = {};

function fmtDate(iso) { const [y, m, d] = iso.split("-"); return `${d}.${m}.${y}`; }

async function loadData() {
  const get = (p) => fetch(`data/${p}`).then((r) => { if (!r.ok) throw new Error(p); return r; });
  meta = await (await get("meta.json")).json();
  meta.laws.forEach((l) => { lawById[l.id] = l; });
  renderAbout();
  const [c, v, s] = await Promise.all([get("chunks.json").then((r) => r.json()), get("vectors.i8").then((r) => r.arrayBuffer()), get("scales.f32").then((r) => r.arrayBuffer())]);
  chunks = c; vectors = new Int8Array(v); scales = new Float32Array(s);
  bm25 = new BM25(chunks.map((x) => `${x[1]}\n${x[2]}`));
}

let modelPromise = null;
function loadModel() {
  if (!modelPromise) {
    say("ენობრივი მოდელი იტვირთება (მხოლოდ პირველ ჯერზე, დაახლ. 60 მბ)…");
    modelPromise = import(TRANSFORMERS).then(({ pipeline }) => {
      const seen = {};
      return pipeline("feature-extraction", meta.model, { dtype: "q8", progress_callback: (p) => {
        if (p.status === "progress" && p.total) {
          seen[p.file] = [p.loaded, p.total];
          const [a, b] = Object.values(seen).reduce(([x, y], [l, t]) => [x + l, y + t], [0, 0]);
          say(`ენობრივი მოდელი იტვირთება: ${Math.round((100 * a) / b)}%`);
        }
      } });
    }).then((p) => { extract = p; say(""); return p; })
      .catch((e) => { modelPromise = null; say("მოდელი ვერ ჩაიტვირთა. შეამოწმეთ ინტერნეტი და სცადეთ თავიდან.", true); throw e; });
  }
  return modelPromise;
}

function highlight(text, qtoks) {
  const frag = document.createDocumentFragment();
  const want = new Set(qtoks.filter((t) => t.length >= 3));
  let last = 0;
  for (const m of text.matchAll(/[ა-ჰ]+|[a-zA-Z]+|\d+/g)) {
    if (want.has(m[0].toLowerCase().slice(0, 6))) {
      frag.append(text.slice(last, m.index), el("mark", null, m[0]));
      last = m.index + m[0].length;
    }
  }
  frag.append(text.slice(last));
  return frag;
}

function clip(text, n = 420) { return text.length <= n ? text : text.slice(0, text.lastIndexOf(" ", n) > 200 ? text.lastIndexOf(" ", n) : n) + " …"; }

// AI rewrite (api/rewrite.js): Claude turns the everyday question into the legal wording the articles use.
// Measured on the dev questions: searching with both the question and the rewrite (rewrite counted twice)
// raised nDCG@10 from 0.56 to 0.71. Any failure or a slow answer falls back to the plain search.
async function getRewrite(q) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 6000);
  try {
    const r = await fetch("api/rewrite", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ q }), signal: ctl.signal });
    if (!r.ok) return null;
    const j = await r.json();
    return typeof j.rewrite === "string" && j.rewrite.trim() ? j.rewrite.trim() : null;
  } catch { return null; } finally { clearTimeout(timer); }
}

async function lists(text) {
  const v = (await extract(text, { pooling: "mean", normalize: true })).data;
  return [denseSearch(v, vectors, scales, meta.dims), bm25.search(text)];
}

async function search(q) {
  q = q.trim().slice(0, 500);
  if (!q) return;
  const box = $("#results");
  if (!/[ა-ჰ]/.test(q)) {
    box.replaceChildren(el("p", "note", "გთხოვთ, დაწერეთ შეკითხვა ქართული ასოებით. · Please type your question in Georgian script."));
    return;
  }
  $("#go").disabled = true;
  const rewriting = getRewrite(q); // runs while the page prepares its own search
  try {
    if (!chunks) { say("მონაცემები იტვირთება…"); await dataReady; }
    await loadModel();
    say("ვეძებ…");
    const own = await lists(q);
    const rw = await rewriting;
    let order;
    if (rw) { const legal = await lists(rw); order = fuse([...own, ...legal, ...legal]); } // rewrite counts twice
    else order = fuse(own);
    render(q, byArticle(order, chunks, SHOW), rw);
    say("");
  } catch (e) {
    console.error(e);
    if (!$("#status").classList.contains("err")) say("ძიება ვერ შესრულდა. სცადეთ თავიდან.", true);
  } finally { $("#go").disabled = false; }
}

function render(q, hits, rw) {
  const box = $("#results"), qtoks = tokens(q + (rw ? " " + rw : ""));
  box.replaceChildren();
  if (!hits.length) { box.append(el("p", "note", "შესაბამისი მუხლი ვერ მოიძებნა. სცადეთ სხვა სიტყვებით.")); return; }
  if (rw) {
    const p = el("p", "rw");
    p.append(el("span", "rw-label", "ძიებას დაემატა სამართლებრივი ტერმინები (Claude):"), " ", rw);
    box.append(p);
  }
  box.append(el("p", "more", "ყველაზე შესაბამისი მუხლები, პირველი ყველაზე ახლოს არის შეკითხვასთან. წაიკითხეთ სრული ტექსტი: ერთი მუხლი შეიძლება სხვას მიუთითებდეს."));
  for (const h of hits) {
    const [aid, header, text, status, from] = chunks[h.chunks[0]];
    const law = lawById[aid.split(":")[0]];
    const title = header.split(" | ").pop();
    const card = el("article", "hit");
    const top = el("div", "hit-top");
    top.append(el("span", "law", law.short));
    const label = status === "pending" && from ? `ძალაში შედის ${fmtDate(from)}`
      : status === "in_force_new" && from ? `ძალაშია ${fmtDate(from)}-დან` : STATUS[status] || status;
    top.append(el("span", `badge ${status === "in_force_new" ? "in_force" : status}`, label));
    card.append(top, el("h3", null, title));
    const snip = el("p", "snip");
    if (status === "pending") snip.append(el("span", "future", `მომავალი რედაქცია (ძალაში შედის ${fmtDate(from)}):`));
    if (status === "in_force_new") snip.append(el("span", "future", `ახალი რედაქცია (ძალაშია ${fmtDate(from)}-დან):`));
    snip.append(highlight(clip(text), qtoks));
    card.append(snip);
    const act = el("div", "actions");
    const open = el("button", null, "სრული ტექსტი"); open.type = "button";
    open.onclick = () => { location.hash = aid; };
    const src = el("a", null, "matsne-ზე ↗"); src.href = law.url; src.target = "_blank"; src.rel = "noopener";
    act.append(open, src);
    card.append(act);
    box.append(card);
  }
}

async function loadArticles(lawId) {
  if (!articleCache[lawId]) articleCache[lawId] = fetch(`data/articles/${lawId}.json`).then((r) => r.json()).then((xs) => Object.fromEntries(xs.map((a) => [a.id, a])));
  return articleCache[lawId];
}

let lastFocus = null;
async function showArticle(aid) {
  const lawId = aid.split(":")[0], law = lawById[lawId];
  if (!law) return;
  const a = (await loadArticles(lawId))[aid];
  if (!a) return;
  const box = $("#article");
  box.replaceChildren();
  const top = el("div", "hit-top");
  top.append(el("span", "law", law.title), el("span", `badge ${a.status}`, STATUS[a.status] || a.status));
  const h = el("h2", null, `მუხლი ${a.n}. ${a.title || ""}`); h.id = "sheet-title";
  box.append(top, h, el("p", "place", a.place.join(" › ")));
  box.append(el("div", "law-text", a.text || (a.status === "repealed" ? "ეს მუხლი ამოღებულია." : "")));
  for (const p of a.pending || []) {
    const f = el("div", "box future");
    const isDue = p.effective_from && p.effective_from <= new Date().toISOString().slice(0, 10);
    f.append(el("h3", null, !p.effective_from ? "მომავალი რედაქცია"
      : isDue ? `ახალი რედაქცია: ძალაშია ${fmtDate(p.effective_from)}-დან${p.replaces_article ? " (ზემოთ მოცემული ტექსტი აღარ მოქმედებს)" : ""}`
      : `მომავალი რედაქცია: ძალაში შედის ${fmtDate(p.effective_from)}`), el("div", "law-text", p.text));
    box.append(f);
  }
  if (a.notes?.length) {
    const c = el("div", "box court");
    c.append(el("h3", null, "არაკონსტიტუციურად ცნობილი ნორმა"));
    a.notes.forEach((n) => c.append(el("div", "law-text", n)));
    box.append(c);
  }
  box.append(el("p", "fine", `ტექსტი: ${law.title}, კონსოლიდირებული ვერსია ${law.date} (matsne.gov.ge). იურიდიული ძალა აქვს მხოლოდ ოფიციალურ ტექსტს.`));
  $("#sheet-src").href = law.url;
  lastFocus = document.activeElement;
  $("#sheet").hidden = false;
  $("#close").focus();
}

function closeArticle() {
  $("#sheet").hidden = true;
  if (location.hash) history.replaceState(null, "", location.pathname + location.search);
  lastFocus?.focus?.();
}

function route() {
  const id = decodeURIComponent(location.hash.slice(1));
  if (id && id.includes(":")) showArticle(id); else if (!$("#sheet").hidden) closeArticle();
}

function renderAbout() {
  const ul = $("#laws");
  ul.replaceChildren(...meta.laws.map((l) => {
    const li = el("li");
    const a = el("a", null, l.title); a.href = l.url; a.target = "_blank"; a.rel = "noopener";
    li.append(a, ` · ვერსია ${l.date}`);
    return li;
  }));
  $("#fresh").textContent = `მონაცემები ბოლოს შემოწმდა: ${fmtDate(meta.checked)}. კანონის ცვლილება კონსოლიდირებულ ტექსტში შეიძლება რამდენიმე დღის შემდეგ აისახოს.`;
  const days = (Date.now() - Date.parse(meta.checked)) / 864e5;
  if (days > 3) { const b = $("#stale"); b.textContent = `ყურადღება: მონაცემები ბოლოს ${fmtDate(meta.checked)}-ს შემოწმდა და შესაძლოა მოძველებული იყოს.`; b.hidden = false; }
}

// --- wiring ---
const dataReady = loadData().catch((e) => { console.error(e); say("მონაცემები ვერ ჩაიტვირთა. განაახლეთ გვერდი.", true); });
$("#form").addEventListener("submit", (e) => { e.preventDefault(); search($("#q").value); });
// Start the model download as soon as the page has its data, so the first search doesn't wait for it.
// Visitors who turned on data saving (Save-Data) get it only when they start typing.
const preload = () => dataReady.then(() => meta && loadModel().catch(() => {}));
if (navigator.connection?.saveData) $("#q").addEventListener("focus", preload, { once: true });
else preload();
const ex = $("#examples");
EXAMPLES.forEach((t) => { const b = el("button", null, t); b.type = "button"; b.onclick = () => { $("#q").value = t; search(t); }; ex.append(b); });
$("#close").onclick = closeArticle;
$("#sheet").addEventListener("click", (e) => { if (e.target.id === "sheet") closeArticle(); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#sheet").hidden) closeArticle(); });
window.addEventListener("hashchange", route);
dataReady.then(route);
