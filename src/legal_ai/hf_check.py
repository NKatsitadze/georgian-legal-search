"""Check that the Hugging Face token (HF_TOKEN, or the local login) may update nkatsitadze/georgian-laws.

    uv run python -m legal_ai.hf_check

Asks Hugging Face who the token belongs to and what it may do; uploads nothing and never prints the token.
Exits with an error when the token is missing or cannot write to the dataset (the daily workflow shows it as failed).
"""

from __future__ import annotations

import os
import sys

from huggingface_hub import HfApi

REPO = "nkatsitadze/georgian-laws"
USER = REPO.split("/")[0]


def can_write(info: dict) -> tuple[bool, str]:
    token = (info.get("auth") or {}).get("accessToken") or {}
    role = token.get("role")
    if role == "write":
        return True, "write token (all your repositories)"
    if role != "fineGrained":
        return False, f"token role is {role!r}, which cannot upload"
    fg = token.get("fineGrained") or {}
    for scope in fg.get("scoped") or []:
        entity, perms = scope.get("entity") or {}, scope.get("permissions") or []
        name, kind = entity.get("name"), entity.get("type")
        if "repo.write" in perms and ((kind == "dataset" and name == REPO) or (kind == "user" and name == USER)):
            return True, f"fine-grained: repo.write on {kind} {name}"
    return False, "fine-grained token without repo.write on " + REPO


def main() -> None:
    token = os.environ.get("HF_TOKEN") or None
    if os.environ.get("GITHUB_ACTIONS") and not token:
        sys.exit("HF_TOKEN is not set (GitHub: Settings → Secrets and variables → Actions → New repository secret)")
    info = HfApi(token=token).whoami()
    meta = (info.get("auth") or {}).get("accessToken") or {}
    ok, why = can_write(info)
    print(f"account: {info.get('name')} | token: {meta.get('displayName')} | {why}")
    if not ok:
        sys.exit(f"this token cannot update {REPO}")
    print(f"OK: the token can update {REPO}")


if __name__ == "__main__":
    main()
