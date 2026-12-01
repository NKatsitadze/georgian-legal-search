"""Export the eye-check samples for the review page.

    uv run python -m legal_ai.review_export tax-code civil-code ...

For each law: (re)writes quality/eye-check/<law>-v<version>.md with the risk-based sample (unless a
reviewer already set its Result), and adds each sampled article to review/data.json with our parsed
version and matsne's own HTML for that article (from the archived page, cleaned to a safe whitelist of
tags and styles), so the reviewer can compare the two side by side without searching on matsne.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import lxml.html

from . import checks
from .build import EYE_CHECK_DIR, LOOSE_PDF_MATCH, PROCESSED, ROOT, eye_check_sample, pick_eye_check
from .laws import LAWS
from .matsne import RAW_DIR
from .parse_html import parse_old_style
from .textnorm import article_key

OUT = ROOT / "review" / "data.json"
SAFE_TAGS = {"p", "div", "span", "b", "strong", "i", "em", "u", "sup", "sub", "br", "table", "tbody", "thead",
             "tr", "td", "th", "center", "ul", "ol", "li"}
SAFE_STYLE = re.compile(r"^(background(?:-color)?|color|font-weight|font-style|text-decoration|text-align)$")


def _clean(el) -> str:
    """Serialize matsne's element with only safe tags (others unwrapped) and safe inline styles."""
    el = lxml.html.fromstring(lxml.html.tostring(el, encoding="unicode"))
    for node in list(el.iter()):
        if not isinstance(node.tag, str):  # comments
            node.drop_tree()
            continue
        tag = node.tag.lower()
        if tag in {"script", "style"}:
            node.drop_tree()
            continue
        if tag == "a" and "urlWithAnnotation" in (node.get("class") or ""):
            node.drop_tree()  # matsne's "#" link marks (kept as metadata, not text)
            continue
        style = "; ".join(
            f"{k.strip().lower()}: {v.strip()}" for k, _, v in (d.partition(":") for d in (node.get("style") or "").split(";"))
            if SAFE_STYLE.match(k.strip().lower()) and not re.search(r"url\(|expression|javascript", v, re.I))
        for attr in list(node.attrib):
            del node.attrib[attr]
        if style:
            node.set("style", style)
        if tag not in SAFE_TAGS and node is not el:
            node.drop_tag()
    html = lxml.html.tostring(el, encoding="unicode")
    return html if el.tag.lower() in SAFE_TAGS else re.sub(r"^<[^>]+>|</[^>]+>$", "", html)


def export(law_ids: list[str]) -> None:
    items = []
    for law_id in law_ids:
        law = LAWS[law_id]
        d = max((PROCESSED / law_id).glob("v*"), key=lambda p: int(p.name[1:]))
        version = int(d.name[1:])
        meta = json.loads((d / "law.json").read_text(encoding="utf-8"))
        articles = [json.loads(x) for x in (d / "articles.jsonl").read_text(encoding="utf-8").splitlines()]
        report = json.loads((d / "report.json").read_text(encoding="utf-8"))
        loose = next(c.get("flagged", []) for c in report if c["number"] == 2)
        flagged = [(x, LOOSE_PDF_MATCH) for x in loose] + checks.text_flags(articles)  # same order as build

        md = EYE_CHECK_DIR / f"{law_id}-v{version}.md"
        if md.exists() and not re.search(r"^Result:\s*(PASS|FAIL)", md.read_text(encoding="utf-8"), re.M):
            md.unlink()  # not reviewed yet: regenerate with the current (smaller) sample
        eye_check_sample(law, articles, version, flagged=flagged)
        sample = pick_eye_check(law, articles, version, flagged)

        raw = (RAW_DIR / meta["raw_html"]).read_text(encoding="utf-8")
        sources = {a.key: a.sources for a in parse_old_style(raw, law.matsne_id).articles}
        pristine = lxml.html.fromstring(raw).getroottree()
        for a, why in sample:
            key = article_key(*a["sort_key"])
            parts, seen = [], set()
            for path in sources.get(key, []):
                found = pristine.xpath(path)
                if found and path not in seen and not any(path.startswith(s + "/") for s in seen):
                    seen.add(path)
                    parts.append(_clean(found[0]))
            items.append({
                "id": f"{law_id}--v{version}--{a['article_id'].split(':', 1)[1]}",
                "law_id": law_id, "law_title": law.title, "version": version,
                "publication_date": meta["publication_date"],
                "article_id": a["article_id"], "number": a["number_display"], "title": a["title"],
                "status": a["status"], "place": a["hierarchy"], "why": why,
                "text": a["text"], "removed_parts": a["removed_parts"], "pending": a["pending"],
                "source_url": a["source_url"], "matsne_html": "".join(parts),
            })
        print(f"{law_id}: {len(sample)} articles")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("[\n" + ",\n".join(json.dumps(i, ensure_ascii=False) for i in items) + "\n]\n", encoding="utf-8")
    print(f"→ {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes, {len(items)} articles)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("law_ids", nargs="+", choices=sorted(LAWS))
    export(ap.parse_args().law_ids)


if __name__ == "__main__":
    main()
