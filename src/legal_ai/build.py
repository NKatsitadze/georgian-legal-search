"""Build one law's dataset files and quality report from the archived matsne HTML + PDF.

    uv run python -m legal_ai.build labor-code

Writes data/processed/<law_id>/v<version>/{law.json, articles.jsonl, chunks.jsonl, report.md, report.json}
and the eye-check sample to quality/eye-check/<law_id>-v<version>.md (kept in git: a person fills it in).
Exits with status 1 if any automatic check fails.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from dataclasses import asdict
from pathlib import Path

from . import checks
from .chunking import MAX_TOKENS, TokenCounter, chunk_text
from .laws import LAWS, Law
from .matsne import MANIFEST, RAW_DIR, fetch
from .parse_html import ParsedDoc, parse_old_style, read_meta
from .parse_pdf import parse_pdf
from .spacing import PdfSpacing
from .textnorm import article_display, article_slug, display_text

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
EYE_CHECK_DIR = ROOT / "quality" / "eye-check"
PARSER_VERSION = "0.1.6"  # 0.1.1: Constitutional Court "void" notes (COURT_NOTE_VOID) leave the text;
                          # Soviet-era signature blocks (CLOSING_START) go to closing_lines
                          # 0.1.2 (batch 1): exact rejoin of split text, footnotes ending in ",", "(ამოღებული",
                          # superscripts repeated across a PDF page break, loss of force read from its header field
                          # 0.1.3 (Criminal Code): footnote misspellings, a court note and its citation on one line,
                          # "7 (ამოღებულია …)", U+2011, chapter titles in centered paragraphs, full-size raised PDF digits
                          # 0.1.4 (Criminal Procedure): annotation links in a heading paragraph go to that article;
                          # swapped label/url and missing "https://" fixed; removed part ending in ".."
                          # 0.1.5 (Civil Procedure): court notes in any wording/over several paragraphs, more court
                          # citations, line breaks inside superscripts, chapter-title links, code sections (General/Special Part)
                          # 0.1.6 (General Administrative Code): a signature line is short (law text can start "საქართველოს
                          # პრეზიდენტი და …")
EMBEDDING_MODEL = "nkatsitadze/georgian-e5-small"


def _manifest() -> list[dict]:
    return [json.loads(line) for line in MANIFEST.read_text(encoding="utf-8").splitlines() if line.strip()]


def _latest(url_suffix: str) -> dict | None:
    rows = [r for r in _manifest() if r["url"].endswith(url_suffix) and r["status"] == 200]
    return max(rows, key=lambda r: r["fetched_at"]) if rows else None


def _known_typos(law_id: str, version: int) -> list[dict]:
    """Mistakes in matsne's own text that we keep as published (quality/source-typos.json).

    An entry also applies to later versions of the law: matsne's typos usually survive amendments, and check 7
    still only accepts that exact text in that exact article, so a changed text is checked again.
    """
    path = ROOT / "quality" / "source-typos.json"
    rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    return [r for r in rows if r["law_id"] == law_id and (version in r["versions"] or version > max(r["versions"]))]


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def article_records(law: Law, doc: ParsedDoc) -> list[dict]:
    m = doc.meta
    url = f"https://matsne.gov.ge/ka/document/view/{law.matsne_id}?publication={m['publication_index']}"
    out = []
    for a in doc.articles:
        text = "\n".join(display_text(p) for p in a.paragraphs)
        out.append({
            "article_id": f"{law.law_id}:{article_slug(a.key)}",
            "law_id": law.law_id,
            "number_display": article_display(a.key),
            "sort_key": list(a.key),
            "title": display_text(a.title),
            "hierarchy": [display_text(h) for h in a.hierarchy],
            "status": a.status,
            "text": text,
            "removed_parts": [display_text(x) for x in a.removed_parts],
            "amendment_refs": a.amendment_refs,
            "court_notes": [display_text(x) for x in a.court_notes],
            "annotations": a.annotations,
            "pending": [{
                "text": "\n".join(display_text(t) for t in p.text),
                "effective_from": p.effective_from.isoformat() if p.effective_from else None,
                "replaces_article": p.replaces_article,
            } for p in a.pending],
            "text_sha256": _sha(text),
            "publication_date": m["publication_date"],
            "publication_index": m["publication_index"],
            "first_seen_publication": m["publication_index"],
            "last_seen_publication": m["publication_index"],
            "source_url": url,
        })
    return out


def build_chunks(law: Law, articles: list[dict], count: TokenCounter):
    chunks = []
    for a in articles:
        header = f"{law.title} | {' > '.join(a['hierarchy'])} | მუხლი {a['number_display']}. {a['title']}"
        if a["status"] == "in_force" and a["text"]:
            chunks += chunk_text(a["article_id"], header, a["text"].split("\n"), count)
        for i, p in enumerate(a["pending"], 1):
            chunks += chunk_text(a["article_id"], header, p["text"].split("\n"), count, status="pending",
                                 effective_from=p["effective_from"], id_suffix=f"~pending{i}")
    return chunks


EYE_CHECK_INTRO = """\
# Eye check: {title}, version {version}

**Why:** the automatic checks compare our text with matsne's own HTML and PDF, so they can't notice a
mistake that both copies share (like the "#" link marks found on 2026-11-24), a wrong *status*, or text
filed under the wrong article. A person reading the article on matsne can.

**How:** open the link (it opens the whole law at this exact version), press Ctrl+F / Cmd+F and search
`მუხლი {{number}}.` to jump to the article. Then compare it with the text below.

**For every article, check these 6 things:**
1. **Title** is the same as on matsne, and "Place in the law" (book > part > chapter) matches the
   headings above the article on matsne.
2. **Start and end**: the first and last sentences are the same. (Parsing errors usually cut off the
   beginning, or glue on text from the next article or chapter.)
3. **Parts and items**: same numbered parts (1., 2., 3¹. …) and lettered items (ა), ბ) …), none missing,
   none extra, in the same order. Counting them is enough for long articles.
4. **Numbers**: amounts, days, percentages and references to other articles are the same.
5. **Nothing extra**: no amendment notes ("საქართველოს 20XX წლის … კანონი №… – ვებგვერდი …"), no chapter
   titles, no symbols like "#". Those belong in the separate lists, not in the text.
6. **Status**: "repealed" articles show "(ამოღებულია)" on matsne; "Removed parts" match matsne's
   "(ამოღებულია …)" lines.

**Ignore:** spacing, line breaks, bold/italics, colors. Superscripts: matsne shows 3¹ as a small raised 1;
here it's written ¹.

Tick a box as `[x]` when the article is fine; otherwise write what's wrong under "Notes". At the end set
the result line to `Result: PASS` (all fine) or `Result: FAIL` (anything wrong).

Result: (not checked yet)

Checked by:
"""


LOOSE_PDF_MATCH = ("the PDF cross-check only matched it loosely (a table, or superscript digits in a different "
                   "order): compare the numbers carefully, e.g. 125² vs 125")
MAX_FLAGGED = 6  # flagged articles in the sample; any others are listed as optional, so a noisy rule can't
                 # turn one eye check into dozens of articles


def pick_eye_check(law: Law, articles: list[dict], version: int, flagged: list[tuple[str, str]] | None = None,
                   n: int = 10) -> list[tuple[dict, str]]:
    """About 10 articles where a person adds the most: risky ones first, random ones only to fill up.

    (Before 2026-11-24 it was 20 with half random; the HTML-vs-PDF cross-check now covers what random
    picks used to catch, so a person's time goes to what no automatic check can judge.)
    """
    picked: dict[str, tuple[dict, str]] = {}

    def take(cands, k, why):
        for a in cands:
            if k <= 0 or len(picked) >= n:
                break
            if a["article_id"] not in picked:
                picked[a["article_id"]] = (a, why)
                k -= 1

    by_number = {a["number_display"]: a for a in articles}
    for number, why in (flagged or [])[:MAX_FLAGGED]:  # flagged by an automatic check: these come first
        if number in by_number:
            take([by_number[number]], 1, why)
    take([a for a in articles if a["pending"] or a["status"] == "pending"], 3,
         "has text that takes effect later (yellow on matsne): check the date, and that the future text is "
         "under \"Pending\", not in the current text")
    take([a for a in articles if a["status"] == "repealed"], 1,
         "repealed: matsne should show only the heading with \"(ამოღებულია)\", no text")
    take([a for a in articles if a["sort_key"][1]], 1,
         "inserted article (superscript number): check it is a separate article, not merged with its neighbor")
    take([a for a in articles if a["removed_parts"]], 1,
         "has removed parts: check the list matches matsne's \"(ამოღებულია …)\" lines")
    take([a for a in articles if " | " in a["text"]], 1, "contains a table: check rows and cells")
    take(sorted(articles, key=lambda a: -len(a["text"])), 1,
         "one of the longest articles: count the numbered parts and lettered items, check the last sentence")
    take([a for a in articles if a.get("annotations")], 1,
         "had matsne \"#\" link marks: check no \"#\" or link text is left in the text")
    rng = random.Random(f"{law.law_id}-{version}")
    rest = [a for a in articles if a["article_id"] not in picked and a["status"] != "repealed"]
    take(rng.sample(rest, min(len(rest), max(0, n - len(picked)))), n, "random pick: general check")
    return sorted(picked.values(), key=lambda x: x[0]["sort_key"])


def eye_check_sample(law: Law, articles: list[dict], version: int, n: int = 10,
                     flagged: list[tuple[str, str]] | None = None) -> tuple[Path, bool | None]:
    """Write (or read the verdict of) the eye-check file for one law version."""
    path = EYE_CHECK_DIR / f"{law.law_id}-v{version}.md"
    if path.exists():  # keep the reviewer's work; read the verdict
        verdict = re.search(r"^Result:\s*(PASS|FAIL)", path.read_text(encoding="utf-8"), re.M)
        return path, (verdict.group(1) == "PASS") if verdict else None

    def items(a):
        return sum(1 for p in a["text"].split("\n") if re.match(r"^[ა-ჰ](?:[¹²³⁴⁵⁶⁷⁸⁹]+)?\)", p))

    def parts(a):
        return sum(1 for p in a["text"].split("\n") if re.match(r"^\d+[¹²³⁴⁵⁶⁷⁸⁹]*\.", p))

    lines = [EYE_CHECK_INTRO.format(title=law.title, version=version)]
    sample = pick_eye_check(law, articles, version, flagged, n)
    for a, why in sample:
        counts = f"{parts(a)} numbered parts, {items(a)} lettered items" if a["text"] else "no text"
        lines += [f"## [ ] Art. {a['number_display']}. {a['title']}  ({a['status']})", "",
                  f"- Look at: {why}", f"- Ours has: {counts}",
                  f"- Place in the law: {' > '.join(a['hierarchy']) or '(top level)'}",
                  f"- Link: {a['source_url']}", "", "```", a["text"] or "(no text)", "```"]
        if a["removed_parts"]:
            lines += ["", "Removed parts: " + "; ".join(a["removed_parts"])]
        for p in a["pending"]:
            lines += ["", f"Pending from {p['effective_from']}:", "```", p["text"], "```"]
        lines += ["", "Notes:", ""]
    in_sample = {a["number_display"] for a, _ in sample}
    by_number = {a["number_display"]: a for a in articles}
    extra = [(x, why) for x, why in (flagged or []) if x not in in_sample and x in by_number]
    if extra:
        lines += ["## Also flagged (optional)", "",
                  "More articles an automatic check flagged. Not part of the result; look if you have time.", ""]
        lines += [f"- Art. {x}: {why} ({by_number[x]['source_url']})" for x, why in extra]
        lines.append("")
    EYE_CHECK_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path, None


def write_report(out: Path, law: Law, doc: ParsedDoc, results: list[checks.Check]) -> bool:
    auto_ok = all(c.passed for c in results if c.number != 10)
    m = doc.meta
    md = [f"# Quality report: {law.title}", "",
          f"- Source: matsne.gov.ge document {law.matsne_id}, version {m['publication_index']} "
          f"(consolidated {m['publication_date']}), parser {PARSER_VERSION}",
          f"- **Automatic checks: {'ALL PASSED' if auto_ok else 'FAILED'}**; eye check: "
          f"{ {True: 'passed', False: 'FAILED', None: 'not done yet'}[results[-1].passed] }", "",
          "| # | check | result | summary |", "|---|---|---|---|"]
    for c in results:
        res = {True: "✅ pass", False: "❌ FAIL", None: "⏳ waiting"}[c.passed]
        md.append(f"| {c.number} | {c.name} | {res} | {c.summary} |")
    for c in results:
        if c.details:
            md += ["", f"## {c.number}. {c.name}", ""] + [f"- {d}" for d in c.details[:200]]
    if m.get("doubtful_spaces"):
        md += ["", "## Doubtful spaces (decided with the PDF)", ""] + [f"- {k}: {v}" for k, v in m["doubtful_spaces"].items()]
    if m.get("unanchored_headings"):
        md += ["", "## Notes", "", "Headings found without matsne's heading link (recognized by their text):", ""]
        md += [f"- {h}" for h in m["unanchored_headings"]]
    (out / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (out / "report.json").write_text(json.dumps([asdict(c) for c in results], ensure_ascii=False, indent=1), encoding="utf-8")
    return auto_ok


def build(law_id: str) -> bool:
    law = LAWS[law_id]
    html_row = _latest(f"/ka/document/view/{law.matsne_id}")
    if not html_row:
        raise SystemExit(f"no archived HTML for {law_id}; fetch /ka/document/view/{law.matsne_id} first")
    raw_html = (RAW_DIR / html_row["file"]).read_text(encoding="utf-8")
    meta = read_meta(raw_html, law.matsne_id)
    version = meta["publication_index"]
    pdf_row = _latest(meta["pdf_path"])
    if not pdf_row:
        print(f"fetching the PDF of version {version} …", file=sys.stderr)
        fetch(meta["pdf_path"], name=f"{law_id}-{law.matsne_id}-v{version}")
        pdf_row = _latest(meta["pdf_path"])
    pdf = parse_pdf(RAW_DIR / pdf_row["file"])
    # the PDF decides doubtful spaces in the HTML (spacing.py); the letter-by-letter check stays independent
    doc = parse_old_style(raw_html, law.matsne_id, spacing=PdfSpacing(pdf.lines))

    from transformers import AutoTokenizer  # heavy import: only when building
    count = TokenCounter(AutoTokenizer.from_pretrained(EMBEDDING_MODEL))

    articles = article_records(law, doc)
    chunks = build_chunks(law, articles, count)

    out = PROCESSED / law_id / f"v{version}"
    out.mkdir(parents=True, exist_ok=True)
    prev_dirs = sorted((p for p in (PROCESSED / law_id).glob("v*") if p != out and int(p.name[1:]) < version),
                       key=lambda p: int(p.name[1:]))
    previous = ([json.loads(x) for x in (prev_dirs[-1] / "articles.jsonl").read_text(encoding="utf-8").splitlines()]
                if prev_dirs else None)

    agree = checks.html_pdf_agree(doc, pdf)
    numbering = checks.numbering(doc)
    text_flags = checks.text_flags(articles)  # shapes that are usually mistakes: shown under check 3
    numbering.flagged = [x for x, _ in text_flags]
    numbering.details += [f"flagged for the eye check: Art. {x}: {why}" for x, why in text_flags]
    flagged = [(x, LOOSE_PDF_MATCH) for x in agree.flagged] + text_flags
    eye_path, eye_done = eye_check_sample(law, articles, version, flagged=flagged)
    results = [
        checks.right_document(law, doc, int(re.search(r"/(\d+)/ge/pdf", pdf_row["url"]).group(1))),
        agree,
        numbering,
        checks.nothing_lost(doc),
        checks.status_markers(doc, articles),
        checks.footnotes_separated(doc, articles),
        checks.clean_characters(doc, _known_typos(law_id, version)),
        checks.chunk_limits(articles, chunks, MAX_TOKENS),
        checks.version_changes(previous, articles),
        checks.eye_check(str(eye_path.relative_to(ROOT)), len(re.findall(r"^## \[", eye_path.read_text(encoding="utf-8"), re.M)), eye_done),
    ]

    (out / "law.json").write_text(json.dumps({
        "law_id": law.law_id, "matsne_id": law.matsne_id, "title": law.title, **doc.meta,
        "title_lines": doc.title_lines, "closing_lines": doc.closing_lines,
        "raw_html": html_row["file"], "raw_html_sha256": html_row["sha256"],
        "raw_pdf": pdf_row["file"], "raw_pdf_sha256": pdf_row["sha256"],
        "fetched_at": html_row["fetched_at"], "parser_version": PARSER_VERSION, "embedding_model": EMBEDDING_MODEL,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(out / "articles.jsonl", "w", encoding="utf-8") as f:
        for a in articles:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
    with open(out / "chunks.jsonl", "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps({**asdict(c), "law_id": law.law_id}, ensure_ascii=False) + "\n")
    ok = write_report(out, law, doc, results)
    for c in results:
        mark = {True: "pass", False: "FAIL", None: "wait"}[c.passed]
        print(f"  [{mark}] {c.number}. {c.name}: {c.summary}")
    print(f"→ {out.relative_to(ROOT)}/report.md")
    return ok


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("law_ids", nargs="+", choices=sorted(LAWS))
    args = ap.parse_args()
    results = [build(law_id) for law_id in args.law_ids]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
