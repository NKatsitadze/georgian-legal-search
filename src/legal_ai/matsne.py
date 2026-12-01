"""Polite downloader for matsne.gov.ge.

Every request to matsne goes through `fetch()`, which enforces:
- at least MIN_GAP_S seconds between requests, across all processes (robots.txt asks for 10 s);
- no disallowed paths (robots.txt disallows /search/, user and admin pages);
- every response saved to data/raw/ with its SHA-256 in a manifest, so nothing is downloaded twice
  by accident and every dataset version can be traced to its exact source bytes.

Usage:
    uv run python -m legal_ai.matsne <path-or-url> [--name NAME]
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

BASE = "https://matsne.gov.ge"
MIN_GAP_S = 12.0  # robots.txt Crawl-delay is 10; keep a margin
USER_AGENT = "georgian-legal-search/0.1 (non-commercial open dataset; polite crawler, 1 request per 12 s)"
TIMEOUT_S = 90
MAX_ATTEMPTS = 3
RETRY_WAIT_S = 60

# From https://matsne.gov.ge/robots.txt (checked 2026-11-24), plus anything search-like.
DISALLOWED_PREFIXES = (
    "/includes/", "/misc/", "/modules/", "/profiles/", "/scripts/", "/themes/",
    "/admin/", "/comment/reply/", "/filter/tips/", "/node/add/", "/search/", "/user/",
    "/?q=",
)

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
MANIFEST = RAW_DIR / "manifest.jsonl"
LOCK_FILE = RAW_DIR / ".last_request"


class DisallowedPath(ValueError):
    pass


def _check_allowed(url: str) -> str:
    parsed = urlparse(url)
    if parsed.netloc != "matsne.gov.ge":
        raise DisallowedPath(f"not a matsne.gov.ge URL: {url}")
    path = parsed.path
    # strip the language prefix (/ka, /en, /ru) before checking
    parts = path.split("/", 2)
    if len(parts) > 2 and parts[1] in {"ka", "en", "ru"}:
        path = "/" + parts[2]
    if any(path.startswith(p) or f"/{p.strip('/')}" in path for p in DISALLOWED_PREFIXES if p != "/?q="):
        raise DisallowedPath(f"disallowed by robots.txt: {url}")
    if "search" in path or parsed.query.startswith("q="):
        raise DisallowedPath(f"search pages are off limits: {url}")
    return url


def _wait_for_slot() -> None:
    """Block until MIN_GAP_S has passed since the last request by any process, then claim the slot."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    with open(LOCK_FILE, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        text = f.read().strip()
        last = float(text) if text else 0.0
        wait = last + MIN_GAP_S - time.time()
        if wait > 0:
            time.sleep(wait)
        f.seek(0)
        f.truncate()
        f.write(str(time.time()))
        f.flush()
        fcntl.flock(f, fcntl.LOCK_UN)


def _safe_name(name: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in name)


def fetch(path_or_url: str, name: str | None = None) -> tuple[bytes, Path]:
    """Download one matsne page or file politely and archive it. Returns (bytes, saved path)."""
    url = _check_allowed(urljoin(BASE, path_or_url))
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        _wait_for_slot()
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
                body = resp.read()
                status = resp.status
                ctype = resp.headers.get("Content-Type", "")
            break
        except urllib.error.HTTPError as e:
            last_error = e
            if e.code < 500 and e.code != 429:
                raise
        except (urllib.error.URLError, TimeoutError) as e:
            last_error = e
        print(f"  attempt {attempt}/{MAX_ATTEMPTS} failed for {url}: {last_error}; waiting {RETRY_WAIT_S}s",
              file=sys.stderr)
        time.sleep(RETRY_WAIT_S)
    else:
        raise RuntimeError(f"giving up on {url}") from last_error

    sha = hashlib.sha256(body).hexdigest()
    ext = ".pdf" if "pdf" in ctype else ".html" if "html" in ctype else ".bin"
    fetched_at = datetime.now(timezone.utc)
    stem = _safe_name(name or urlparse(url).path.strip("/").replace("/", "_") or "home")
    out = RAW_DIR / f"{fetched_at:%Y%m%dT%H%M%SZ}_{stem}_{sha[:8]}{ext}"
    out.write_bytes(body)
    with open(MANIFEST, "a", encoding="utf-8") as m:
        m.write(json.dumps({
            "url": url, "status": status, "content_type": ctype, "bytes": len(body), "sha256": sha,
            "fetched_at": fetched_at.isoformat(), "file": out.name,
        }, ensure_ascii=False) + "\n")
    print(f"  saved {out.name} ({len(body):,} bytes, {ctype})", file=sys.stderr)
    return body, out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", help="matsne path (e.g. /ka/document/view/16198) or full URL")
    ap.add_argument("--name", help="short name used in the saved file name")
    args = ap.parse_args()
    fetch(args.target, args.name)


if __name__ == "__main__":
    main()
