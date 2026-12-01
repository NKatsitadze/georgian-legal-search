"""Daily update (Phase 5): check matsne for new versions of the laws (laws.LAWS) and publish them when the automatic checks pass.

    uv run python -m legal_ai.update            # check, rebuild, print the issues it would open
    uv run python -m legal_ai.update --issues   # also open GitHub issues (the daily workflow, needs `gh`)

For each law: download its current page from matsne (politely: at least 12 s between requests). If matsne has a
newer consolidated version than data/processed:
  - build it (all quality checks, PDF cross-check);
  - checks 1–9 pass: embed it, replace the old version, and open an issue asking Nika for the eye check (check 10);
  - a check fails: keep the old version live, remove the failed build, and open an issue with the report.
Then rebuild web/data and bring the Pinecone search index up to date (pinecone_sync.sync: uploads every law whose
records changed since the last sync, so a failed day is repaired the next day; needs PINECONE_API_KEY). The "last
checked" date on the site moves only if all laws were checked. When a new version was published and HF_TOKEN is
set (GitHub secret), the Hugging Face dataset nkatsitadze/georgian-laws is updated too.
Decision (2026-11-30): new versions go live automatically when checks 1–9 pass; the eye check follows via issue.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import traceback
from datetime import date

from . import hf_release, pinecone_sync, webdata
from .build import EYE_CHECK_DIR, PROCESSED, ROOT, build
from .embed import embed
from .laws import LAWS
from .matsne import RAW_DIR, fetch
from .parse_html import read_meta

REPO = "https://github.com/NKatsitadze/georgian-legal-search/blob/main"


def current_version(law_id: str) -> int:
    return max(int(p.name[1:]) for p in (PROCESSED / law_id).glob("v*"))


def matsne_version(law) -> int:
    body, _ = fetch(f"/ka/document/view/{law.matsne_id}", name=f"{law.law_id}-{law.matsne_id}")
    return read_meta(body.decode("utf-8"), law.matsne_id)["publication_index"]


def changes(law_id: str, version: int) -> str:
    report = json.loads((PROCESSED / law_id / f"v{version}" / "report.json").read_text(encoding="utf-8"))
    c9 = next(c for c in report if c["number"] == 9)
    return c9["summary"] + "\n\n" + "\n".join(f"- {d[:1500]}" for d in c9["details"])


def run() -> list[dict]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    issues, all_checked = [], True
    for law_id, law in LAWS.items():
        try:
            old, new = current_version(law_id), matsne_version(law)
            if new <= old:
                print(f"{law_id}: no new version (v{old})")
                continue
            print(f"{law_id}: new version v{new} (we have v{old}); building …")
            out = PROCESSED / law_id / f"v{new}"
            if build(law_id):
                embed(law_id)
                shutil.rmtree(PROCESSED / law_id / f"v{old}")
                eye = EYE_CHECK_DIR / f"{law_id}-v{new}.md"
                issues.append({
                    "title": f"Eye check: {law.title}, version {new}",
                    "body": (f"A new consolidated version of **{law.title}** (matsne version {new}) passed checks 1–9 and "
                             f"is now live on the site.\n\nPlease do the eye check: open "
                             f"[{eye.relative_to(ROOT)}]({REPO}/{eye.relative_to(ROOT)}), compare each article with "
                             f"[matsne](https://matsne.gov.ge/ka/document/view/{law.matsne_id}?publication={new}), and set "
                             f"`Result: PASS` (or `FAIL` with notes).\n\n**Changes since version {old}:** {changes(law_id, new)}\n\n"
                             f"Full report: [{(out / 'report.md').relative_to(ROOT)}]({REPO}/{(out / 'report.md').relative_to(ROOT)})")})
            else:
                report = (out / "report.md").read_text(encoding="utf-8")
                shutil.rmtree(out)
                issues.append({
                    "title": f"Update blocked: {law.title}, version {new} failed automatic checks",
                    "body": (f"matsne published version {new} of **{law.title}**, but it failed the automatic quality checks, "
                             f"so the site still shows version {old}.\n\n" + report[:60000])})
        except Exception as e:  # one law failing must not stop the others
            all_checked = False
            issues.append({"title": f"Update error: {law.title}",
                           "body": f"The daily check of **{law.title}** failed:\n\n```\n{traceback.format_exc()[-6000:]}\n```"})
            print(f"{law_id}: ERROR {e}")
    prev = json.loads((webdata.OUT / "meta.json").read_text(encoding="utf-8")).get("checked")
    webdata.build(checked=date.today().isoformat() if all_checked else prev)
    try:  # the search index (main search source); data/processed in git stays the backup
        pinecone_sync.sync()
    except Exception:
        issues.append({"title": "Update error: Pinecone sync",
                       "body": f"The search index could not be updated, so search may show older text than the article "
                               f"view. The next daily run retries.\n\n```\n{traceback.format_exc()[-6000:]}\n```"})
    published = [i for i in issues if i["title"].startswith("Eye check:")]
    if published and os.environ.get("HF_TOKEN"):  # keep the Hugging Face laws dataset current
        try:
            hf_release.laws_release()
            hf_release.upload(["georgian-laws"])
        except Exception:
            issues.append({"title": "Update error: Hugging Face upload",
                           "body": f"The new law version is live on the site, but the dataset upload failed:\n\n```\n"
                                   f"{traceback.format_exc()[-6000:]}\n```"})
    return issues


def open_issues(issues: list[dict]) -> None:
    """Open each issue unless an open one with the same title exists (repeated daily errors stay one issue)."""
    existing = json.loads(subprocess.run(["gh", "issue", "list", "--state", "open", "--limit", "200", "--json", "title"],
                                         capture_output=True, text=True, check=True).stdout)
    titles = {i["title"] for i in existing}
    for i in issues:
        if i["title"] in titles:
            print(f"issue already open: {i['title']}")
            continue
        subprocess.run(["gh", "issue", "create", "--title", i["title"], "--body", i["body"]], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--issues", action="store_true", help="open GitHub issues with gh (the daily workflow)")
    args = ap.parse_args()
    issues = run()
    for i in issues:
        print(f"\nISSUE: {i['title']}\n{i['body'][:800]}")
    if args.issues and issues:
        open_issues(issues)


if __name__ == "__main__":
    main()
