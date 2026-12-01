// The search page. The question is embedded here, in the browser, by the e5 model; the search itself runs on
// the server (api/ask.js, over Pinecone), together with the AI rewrite (api/rewrite.js).
const TRANSFORMERS = "https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2";
const SHOW = 10; // articles per search
// Shown before "show more". Dev questions (Haiku reranking): the first correct article is in the top 5 for 95%
// of them and in the top 10 for 98%, so 6-10 stay one click away instead of being cut.
const FIRST = 5;
let expanded = false; // the visitor opened articles 6-10 for this search (kept when the reranked list replaces it)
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
// Progress steps under the search box: 1 search, 2 ordering, 3 quotes; 0 hides them.
const steps = (n) => {
  const ol = $("#steps");
  ol.hidden = !n;
  [...ol.children].forEach((li, i) => {
    li.dataset.state = i + 1 < n ? "done" : i + 1 === n ? "active" : "pending";
    if (i + 1 === n) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
  });
};

let meta, extract, lawById = {};
const articleCache = {};

function fmtDate(iso) { if (!iso) return ""; const [y, m, d] = iso.split("-"); return `${d}.${m}.${y}`; }
// Word prefixes, as the keyword search uses them (for highlighting matched words).
function tokens(text) { return (text.toLowerCase().match(/[ა-ჰ]+|[a-z]+|\d+/g) || []).map((w) => w.slice(0, 6)); }

async function loadData() {
  const r = await fetch("data/meta.json");
  if (!r.ok) throw new Error("meta.json");
  meta = await r.json();
  meta.laws.forEach((l) => { lawById[l.id] = l; });
  renderAbout();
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

async function embed(text) {
  return Array.from((await extract(text, { pooling: "mean", normalize: true })).data);
}

// api/ask answers with NDJSON events, one per line; `on(event)` gets each as soon as it arrives.
async function ask(body, on) {
  const r = await fetch("api/ask", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok || !r.body) throw new Error(`ask ${r.status}`);
  const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
  let buf = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += value;
    let nl;
    while ((nl = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, nl).trim();
      buf = buf.slice(nl + 1);
      if (line) on(JSON.parse(line));
    }
  }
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
  expanded = false;
  steps(1);
  $("#answer").hidden = true; $("#answer").replaceChildren();
  const rewriting = getRewrite(q); // runs while the page prepares its own search
  try {
    if (!meta) { say("მონაცემები იტვირთება…"); await dataReady; }
    await loadModel();
    say(""); // the progress steps show what's happening now
    const qvec = await embed(q);
    const rw = await rewriting;
    const rwvec = rw ? await embed(rw) : null;
    let got = false;
    await ask({ q, qvec, rw, rwvec }, (ev) => {
      // First the fast search results, then (a few seconds later) the same search reordered by Claude.
      if (ev.type === "results") { got = true; render(q, ev.items.slice(0, SHOW), rw); steps(2); }
      else if (ev.type === "reranked") { render(q, ev.items.slice(0, SHOW), rw, true); steps(3); }
      else if (ev.type === "answer") renderAnswer(ev);
      else if (ev.type === "error") throw new Error(ev.error);
    });
    if (!got) throw new Error("no results event");
    say("");
  } catch (e) {
    console.error(e);
    if (!$("#status").classList.contains("err")) say("ძიება ვერ შესრულდა. სცადეთ თავიდან.", true);
  } finally { $("#go").disabled = false; steps(0); }
}

function render(q, hits, rw, reranked = false) {
  const box = $("#results"), qtoks = tokens(q + (rw ? " " + rw : ""));
  box.replaceChildren();
  if (!hits.length) { box.append(el("p", "note", "შესაბამისი მუხლი ვერ მოიძებნა. სცადეთ სხვა სიტყვებით.")); return; }
  if (rw) {
    const p = el("p", "rw");
    p.append(el("span", "rw-label", "ძიებას დაემატა სამართლებრივი ტერმინები:"), " ", rw);
    box.append(p);
  }
  box.append(el("p", "more", (reranked ? "მუხლები დალაგებულია შესაბამისობით: პირველი ყველაზე მეტად პასუხობს შეკითხვას. " : "ყველაზე შესაბამისი მუხლები, პირველი ყველაზე ახლოს არის შეკითხვასთან. ") + "წაიკითხეთ სრული ტექსტი: ერთი მუხლი შეიძლება სხვას მიუთითებდეს."));
  const extra = [];
  for (const h of hits) {
    const { article: aid, header, text, status, from } = h;
    const law = lawById[h.law] || lawById[aid.split(":")[0]];
    if (!law) continue;
    const title = header.split(" | ").pop();
    const card = el("article", "hit");
    card.dataset.article = aid; // the answer box adds its citation number here (renderAnswer)
    const top = el("div", "hit-top");
    top.append(el("span", "law", law.short));
    const label = status === "pending" && from ? `ძალაში შედის ${fmtDate(from)}`
      : status === "in_force_new" && from ? `ძალაშია ${fmtDate(from)}-დან` : STATUS[status] || status;
    top.append(el("span", `badge ${status === "in_force_new" ? "in_force" : status}`, label));
    card.append(top, el("h3", null, title));
    const snip = el("p", "snip");
    if (status === "pending") snip.append(el("span", "future", from ? `მომავალი რედაქცია (ძალაში შედის ${fmtDate(from)}):` : "მომავალი რედაქცია:"));
    if (status === "in_force_new" && from) snip.append(el("span", "future", `ახალი რედაქცია (ძალაშია ${fmtDate(from)}-დან):`));
    snip.append(highlight(clip(text), qtoks));
    card.append(snip);
    const act = el("div", "actions");
    const open = el("button", null, "სრული ტექსტი"); open.type = "button";
    open.onclick = () => { location.hash = aid; };
    const src = el("a", null, "matsne-ზე ↗"); src.href = law.url; src.target = "_blank"; src.rel = "noopener";
    act.append(open, src);
    card.append(act);
    if (box.querySelectorAll(".hit").length >= FIRST) { card.hidden = !expanded; extra.push(card); }
    box.append(card);
  }
  if (extra.length && !expanded) {
    const more = el("button", "show-more", `კიდევ ${extra.length} მუხლის ნახვა`); more.type = "button";
    more.onclick = () => { expanded = true; extra.forEach((c) => { c.hidden = false; }); more.remove();
      const h = extra[0].querySelector("h3"); h.tabIndex = -1; h.focus(); }; // keyboard users land on article 6
    box.append(more);
  }
}

// Stage 4: the answer is made of exact quotes from the top articles (checked word for word on the server);
// Claude only picks them and adds a short topic label. The fixed note says when the articles don't cover it.
function renderAnswer(ev) {
  const box = $("#answer");
  box.replaceChildren();
  if (!ev.parts?.length && !ev.missing) return;
  box.append(el("h2", null, "რას ამბობს კანონი"));
  if (ev.missing) box.append(el("p", "missing", ev.missing));
  for (const p of ev.parts || []) {
    const item = el("div", "quote");
    const head = el("div", "quote-head");
    const chip = el("a", "cite", String(p.n)); chip.href = `#${p.article}`; chip.setAttribute("aria-label", `წყარო ${p.n}`);
    const link = el("a", "quote-src", p.title); link.href = `#${p.article}`;
    head.append(chip, el("span", "quote-label", p.label), link);
    item.append(head, el("blockquote", null, p.quote));
    box.append(item);
    // The same number on the article card the quote came from (matched by id, not position).
    const card = [...document.querySelectorAll("#results .hit")].find((c) => c.dataset.article === p.article);
    const top = card?.querySelector(".hit-top");
    if (top && ![...top.querySelectorAll(".cite")].some((c) => c.textContent === String(p.n))) {
      const mark = el("span", "cite", String(p.n)); mark.title = "ციტირებულია პასუხში";
      top.prepend(mark);
    }
  }
  box.append(el("p", "fine", "ციტატები სიტყვასიტყვით არის აღებული მოძიებული მუხლებიდან. ეს არის კანონის ტექსტი და არა იურიდიული რჩევა თქვენს საქმეზე; წაიკითხეთ მუხლი სრულად."));
  box.hidden = false;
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
// Clear button inside the search box: shown only when there is text.
const syncClear = () => { $("#clear").hidden = !$("#q").value; };
$("#q").addEventListener("input", syncClear);
$("#clear").onclick = () => { $("#q").value = ""; syncClear(); $("#q").focus(); };
// Start the model download as soon as the page has its data, so the first search doesn't wait for it.
// Visitors who turned on data saving (Save-Data) get it only when they start typing.
const preload = () => dataReady.then(() => meta && loadModel().catch(() => {}));
if (navigator.connection?.saveData) $("#q").addEventListener("focus", preload, { once: true });
else preload();
const ex = $("#examples");
EXAMPLES.forEach((t) => { const b = el("button", null, t); b.type = "button"; b.onclick = () => { $("#q").value = t; syncClear(); search(t); }; ex.append(b); });
$("#close").onclick = closeArticle;
$("#sheet").addEventListener("click", (e) => { if (e.target.id === "sheet") closeArticle(); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#sheet").hidden) closeArticle(); });
window.addEventListener("hashchange", route);
dataReady.then(route);
