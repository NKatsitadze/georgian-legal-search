"""Write the overall quality report for the whole dataset: quality/REPORT.md.

    uv run python -m legal_ai.quality_report

Reads only what the builds wrote (data/processed/<law>/v<n>/{law.json, articles.jsonl, chunks.jsonl,
report.json}) and the eye-check files, so the numbers always match the data. Fails (exit 1) if a law has
no build, or any check did not pass.
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from collections import Counter
from datetime import date

from .build import EYE_CHECK_DIR, PROCESSED, ROOT
from .laws import LAWS

OUT = ROOT / "quality" / "REPORT.md"
TYPOS = ROOT / "quality" / "source-typos.json"


def _latest(law_id: str):
    dirs = sorted((PROCESSED / law_id).glob("v*"), key=lambda p: int(p.name[1:]))
    return dirs[-1] if dirs else None


def _jsonl(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _eye(law_id: str, version: int) -> dict:
    path = EYE_CHECK_DIR / f"{law_id}-v{version}.md"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    result = re.search(r"^Result:\s*(\S+)", text, re.M)
    who = re.search(r"^Checked by:\s*(.*)$", text, re.M)
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "result": result.group(1) if result else "missing",
        "checked_by": who.group(1).strip() if who else "",
        "articles": len(re.findall(r"^## \[", text, re.M)),
        "ticked": len(re.findall(r"^## \[x\]", text, re.M | re.I)),
    }


def collect() -> list[dict]:
    rows = []
    for law_id, law in LAWS.items():
        d = _latest(law_id)
        if d is None:
            sys.exit(f"{law_id}: no build in {PROCESSED / law_id}")
        meta = json.loads((d / "law.json").read_text(encoding="utf-8"))
        arts, chunks = _jsonl(d / "articles.jsonl"), _jsonl(d / "chunks.jsonl")
        checks = json.loads((d / "report.json").read_text(encoding="utf-8"))
        eye = _eye(law_id, meta["publication_index"])
        # The eye check (10) is done after the build, so report.json can hold None; the file has the verdict.
        checks[-1]["passed"] = {"PASS": True, "FAIL": False}.get(eye["result"])
        status = Counter(a["status"] for a in arts)
        tokens = [c["token_count"] for c in chunks]
        rows.append({
            "law_id": law_id, "title": law.title, "matsne_id": law.matsne_id, "meta": meta,
            "version": meta["publication_index"], "versions": meta["versions_count"],
            "date": meta["publication_date"], "fetched": meta["fetched_at"][:10],
            "articles": len(arts), "in_force": status["in_force"], "repealed": status["repealed"],
            "future_only": status["pending"],
            "pending_blocks": sum(len(a["pending"]) for a in arts),
            "pending_dates": sorted({p["effective_from"] for a in arts for p in a["pending"]}),
            "removed_parts": sum(len(a["removed_parts"]) for a in arts),
            "footnotes": sum(len(a["amendment_refs"]) for a in arts),
            "annotations": sum(len(a["annotations"]) for a in arts),
            "chars": sum(len(a["text"]) for a in arts),
            "chunks": len(chunks), "pending_chunks": sum(c["status"] == "pending" for c in chunks),
            "tok_median": int(statistics.median(tokens)), "tok_max": max(tokens),
            "checks": checks, "passed": sum(c["passed"] is True for c in checks),
            "failed": sum(c["passed"] is False for c in checks), "pending": sum(c["passed"] is None for c in checks),
            "eye": eye,
        })
    return rows


def _fmt(n: int) -> str:
    return f"{n:,}"


def render(rows: list[dict]) -> str:
    total = lambda k: sum(r[k] for r in rows)  # noqa: E731
    all_ok = all(r["passed"] == len(r["checks"]) for r in rows)
    typos = json.loads(TYPOS.read_text(encoding="utf-8")) if TYPOS.exists() else []
    L = [
        "# Quality report: Georgian laws dataset v0",
        "",
        f"Generated {date.today().isoformat()} by `uv run python -m legal_ai.quality_report` from the builds in",
        "`data/processed/`. Each law also has its own detailed report (`data/processed/<law>/v<n>/report.md`).",
        "",
        "## Result",
        "",
        (f"**All {len(rows[0]['checks'])} checks pass for all {len(rows)} laws.**" if all_ok
         else "**Some checks fail: not releasable.**" if any(r["failed"] for r in rows)
         else "**Automatic checks pass; eye checks pending for: "
              + ", ".join(r["law_id"] for r in rows if r["pending"]) + ".**")
        + f" {_fmt(total('articles'))} articles ({_fmt(total('in_force'))} in force, "
        f"{_fmt(total('repealed'))} repealed, {total('future_only')} that exist only as future text), "
        f"{total('pending_blocks')} blocks of text not yet in force, {_fmt(total('chunks'))} search chunks.",
        "",
        "| law | matsne ID | version used | consolidated | articles | in force | repealed | future only "
        "| pending blocks | removed parts | footnotes | chunks | checks |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        L.append(f"| {r['law_id']} | {r['matsne_id']} | {r['version']} of 0–{r['versions'] - 1} | {r['date']} "
                 f"| {_fmt(r['articles'])} | {_fmt(r['in_force'])} | {r['repealed']} | {r['future_only']} "
                 f"| {r['pending_blocks']} | {r['removed_parts']} | {_fmt(r['footnotes'])} | {_fmt(r['chunks'])} "
                 f"| {r['passed']}/{len(r['checks'])} |")
    L.append(f"| **total** | | | | **{_fmt(total('articles'))}** | **{_fmt(total('in_force'))}** "
             f"| **{total('repealed')}** | **{total('future_only')}** | **{total('pending_blocks')}** "
             f"| **{total('removed_parts')}** | **{_fmt(total('footnotes'))}** | **{_fmt(total('chunks'))}** | |")
    L += [
        "",
        f"All files were downloaded from matsne.gov.ge on {min(r['fetched'] for r in rows)}. \"Future only\" "
        "articles have no text in force yet; their future text is in `pending`. \"Footnotes\" are the notes "
        "naming the amending laws, kept out of the article text.",
        "",
        "## The checks, across all laws",
        "",
        "| # | check | result per law |",
        "|---|---|---|",
    ]
    for i, c in enumerate(rows[0]["checks"]):
        mark = {True: "✅", False: "❌", None: "⏳ pending"}
        per = "; ".join(f"{r['law_id']}: {mark[r['checks'][i]['passed']]}" for r in rows)
        L.append(f"| {c['number']} | {c['name']} | {per} |")
    L += [
        "",
        "What the main checks mean in practice:",
        "",
        "- **HTML and PDF agree (2).** Each law's web page and its PDF (same version) are read by two separate "
        "readers. Every article must exist in both, with the same letters and digits. Results:",
    ]
    for r in rows:
        L.append(f"  - {r['law_id']}: {r['checks'][1]['summary']}")
    flagged = {r["law_id"]: len(r["checks"][1].get("flagged", [])) for r in rows}
    if any(flagged.values()):
        L.append("  - Articles matched only loosely (same letters and digit counts, but the PDF reader placed a "
                 "raised digit or a table cell differently): "
                 + ", ".join(f"{k} {v}" for k, v in flagged.items() if v)
                 + ". All of them were put into the eye-check sample first.")
    for r in rows:
        m = re.match(r"(\d+) articles in HTML, (\d+) in PDF", r["checks"][1]["summary"])
        if m and m.group(1) != m.group(2):
            L.append(f"  - {r['law_id']} has {int(m.group(1)) - int(m.group(2))} fewer articles in the PDF count: "
                     "new future articles that sit in one bracket with the article before them (e.g. 103³ and "
                     "103⁴) are read into that article's span by the PDF reader, and their text is compared there.")
    L += [
        "- **Nothing lost (4).** Every line of the document body ends up in exactly one field (article text, "
        "title, footnotes, removed parts, pending text, closing block):",
    ]
    for r in rows:
        L.append(f"  - {r['law_id']}: {r['checks'][3]['summary']}")
    L += [
        "- **Chunks fit the search model (8).** georgian-e5-small reads at most 512 tokens and silently cuts "
        "the rest, so every chunk is counted with its own tokenizer, header included. Max per law: "
        + ", ".join(f"{r['law_id']} {r['tok_max']}" for r in rows) + ".",
        "- **Changes explained (9)** compares with the previous build. This is the first build of every law, "
        "so there is nothing to compare yet; it starts working with the daily updates (Phase 5).",
        "",
        "## Eye check (check 10)",
        "",
        "Automatic checks compare our text with matsne's own HTML and PDF, so they cannot see a mistake both "
        "copies share, a wrong status, or text filed under the wrong article. A person compared sample "
        "articles with matsne's page. Samples were picked by risk (pending text, loose PDF matches, repealed, "
        "inserted, removed parts, tables, the longest), with random picks only to fill up.",
        "",
        "| law | articles checked | result | checked by |",
        "|---|---|---|---|",
    ]
    for r in rows:
        e = r["eye"]
        L.append(f"| {r['law_id']} | {e['ticked']}/{e['articles']} | {e['result']} | {e['checked_by']} |")
    eye_total = sum(r["eye"]["articles"] for r in rows)
    L += [
        "",
        f"{eye_total} articles in total. The Labor Code (the first law built) had 20 articles, half of them "
        "random; the others had 10 each, reviewed on a side-by-side page (matsne's rendering next to ours).",
        "",
        "**How thorough:** the review page recorded the time of each verdict. Administrative Offences, Tax and "
        "Civil Code got about 5–17 seconds per article; Personal Data about 3 s, Entrepreneurs and Consumer "
        "Rights about 1–2 s, which is too fast to compare long articles in full. For those three laws the eye "
        "check is a quick look; the automatic HTML-vs-PDF comparison (check 2) is the main evidence.",
        "",
        "**Problems reported:** one (Civil Code Art. 172: a removed part listed separately). It was a "
        "misunderstanding: matsne shows the same line, and removed parts are kept out of the article text by "
        "design. No error was found in the eye checks.",
        "",
        "**What the eye check did not cover:** reviewers were told to ignore spacing, so it could not catch the "
        "spacing problems fixed after it (see below). 12 reviewed articles changed in that fix (Tax 7, "
        "Administrative Offences 4, Civil 1), in whitespace only; letters, numbers, structure and status, "
        "which the verdicts were about, are unchanged.",
        "",
        "**What the eye check missed:** old-format footnote lines at the end of Administrative Offences articles "
        "(see below). Reviewers approved sampled articles that ended with such a line, including a repealed article "
        "(Art. 3) whose only text was a 1992 citation: a citation at the end of an article is easy to read as part "
        "of it. They were found later, by the agents drafting test questions, and are fixed. Lesson: the sample "
        "review checks what it is asked to check; footnote and status rules need automatic checks.",
        "",
        "## Errors in the official text",
        "",
        "Kept exactly as published, not corrected (listed in `quality/source-typos.json`):",
        "",
    ]
    L += [f"- {t['law_id']} version {', '.join(map(str, t['versions']))}, Art. {t['article']}: "
          f"\"{t['text']}\": {t['reason']}" for t in typos] or ["- none"]
    L += [
        "",
        "## Problems found and fixed while building",
        "",
        "Most checks failed at first on some law. The main problems, and what each would have done to the "
        "data if unnoticed (details in `docs/matsne-structure.md`):",
        "",
        "- An article without matsne's heading link (Labor Code 14¹) was silently merged into the article "
        "before it. Caught only by the PDF comparison.",
        "- Small \"#\" link marks (matsne's annotations) were inside the text in both HTML and PDF, so the "
        "letter-only comparison missed them: 20 in the Labor Code. Now removed and kept as metadata, and a "
        "character whitelist check fails on any unexpected symbol.",
        "- Word-made HTML puts line breaks inside numbers and words (\"№1 58 8\"). Each such spot is decided "
        "with the PDF.",
        "- Found while writing this report (all fixed, all laws rebuilt and re-embedded): (a) a source-code line break right "
        "before punctuation was given a space (\"57⁴ , 63\"), because the PDF lookup sees only letters and "
        "digits and found the space after the comma; (b) table cells joined every styled piece with a space "
        "(\"ცოცხალი , ანუ\", \"(G allus\") and kept line breaks inside rows. The table check compares "
        "characters without spaces, so it could not see either; (c) a line break at the edge of a text piece "
        "(\"ა )\") was not treated as doubtful. Together 1,081 wrong spaces (Tax 759, Administrative "
        "Offences 214, Civil 105, Labor 3): 889 next to punctuation, 192 elsewhere (inside words such as "
        "\"G allus\" and \"ხე ლშეკრულების\", around hyphens, line breaks inside table rows). Every change was "
        "verified to be whitespace only. Check 7 now fails on any space next to punctuation that is not "
        "matsne's own.",
        "- Found while drafting test questions (2026-11-25; the drafting agents flagged odd lines in the articles "
        "they read; all fixed, all laws rebuilt and re-embedded): (a) 678 footnote lines in older formats (Soviet-era "
        "Presidium decrees, the 1992 State Council decree, 1991–1995 laws in the Parliament gazette) were left in the "
        "Administrative Offences text, in 327 articles; 87 of them were repealed articles whose text should be empty; "
        "(b) footnotes inside future text, and 27 footnotes filed as chapter headings (Personal Data, Entrepreneurs); "
        "(c) a Constitutional Court note inside Civil Code Art. 185, now kept in `court_notes`; (d) **three Civil Code "
        "articles in force were marked repealed** (289⁵, 918, 1402), because their titles contain the word "
        "\"ძალადაკარგულად\" (declaring something invalid), so they had no search chunks. New checks: footnote-like "
        "lines anywhere outside the footnote list fail check 6, and a repealed article with text fails check 5 (which "
        "is how (d) was found).",
        "- Footnotes in a dozen formats, and removed items in many shapes, were left in the article text "
        "(166 removed items in the Tax Code at first). Wider patterns, plus a check that fails if anything "
        "footnote-like or removal-like remains.",
        "- Text not yet in force: one bracket holding several new articles; a new article whose opening "
        "\"[\" matsne left out (found by its yellow highlight); an article that will be repealed in 2030.",
        "- The PDF reader lost or misplaced superscripts (fixed distance, page breaks, footnote-dense pages) "
        "and read lines repeated across page breaks twice.",
        "- Structured laws: nested tables were read twice (the signature block appeared twice).",
        "",
        "## Known limitations",
        "",
        f"- Only these {len(rows)} laws; no subordinate acts (their consolidated versions are a paid matsne service), no "
        "court practice, no Constitutional Court decisions (only the notes matsne attaches to articles, kept in "
        "`court_notes`).",
        "- Dates are per **consolidated version of the whole law**, not per article: matsne does not give an "
        "effective date for each article. Future dates are stored where matsne states them.",
        "- A consolidated version can lag behind the official publication of an amendment.",
        "- Spacing follows the PDF where it can be decided; elsewhere it follows what a browser shows. Tables "
        "are flattened to text, one row per line.",
        "- Cross-references between articles (`cross_refs` in the plan) are not extracted yet.",
        "- The search model's tokenizer reads \"3¹\" as \"31\", so searching by an inserted article's number "
        "is unreliable with vectors alone (Phase 3 tests keyword search for this).",
        "",
        "**matsne.gov.ge is the authoritative source.** This dataset is a convenience copy for search and "
        "research; for anything that matters, read the law on matsne.",
        "",
    ]
    return "\n".join(L)


def main() -> None:
    rows = collect()
    OUT.write_text(render(rows), encoding="utf-8")
    bad = [r["law_id"] for r in rows if r["failed"]]
    pending = [r["law_id"] for r in rows if r["pending"]]
    print(f"→ {OUT.relative_to(ROOT)}" + (f"; FAILING: {', '.join(bad)}" if bad else "; no failing checks")
          + (f"; eye check pending: {', '.join(pending)}" if pending else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
