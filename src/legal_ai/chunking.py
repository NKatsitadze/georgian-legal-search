"""Split articles into search chunks that fit the search model's input limit.

One chunk per article when it fits. Otherwise consecutive paragraphs (numbered parts) are grouped up to
the limit; a paragraph that is too long on its own is split at sentence ends, then at words. Every
chunk starts with a header (law, chapter, article number and title), counted in the limit.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MAX_TOKENS = 512  # georgian-e5-small's input limit, special tokens included
SAFETY = 4


@dataclass
class Chunk:
    chunk_id: str
    article_id: str
    header: str
    text: str
    token_count: int
    status: str  # in_force | pending
    effective_from: str | None = None

    @property
    def full_text(self) -> str:
        return f"{self.header}\n{self.text}"


class TokenCounter:
    def __init__(self, tokenizer):
        self.tok = tokenizer

    def __call__(self, text: str, special: bool = True) -> int:
        return len(self.tok(text, add_special_tokens=special)["input_ids"])


def _split_long(paragraph: str, budget: int, count: TokenCounter) -> list[str]:
    """Split one paragraph at sentence ends (then words) into pieces of at most `budget` tokens."""
    sentences = [s for s in re.split(r"(?<=[.;:])\s+", paragraph) if s]
    pieces: list[str] = []
    for sentence in sentences:
        if count(sentence, special=False) <= budget:
            pieces.append(sentence)
            continue
        words, cur = sentence.split(" "), []
        for w in words:
            if cur and count(" ".join(cur + [w]), special=False) > budget:
                pieces.append(" ".join(cur))
                cur = []
            cur.append(w)
        if cur:
            pieces.append(" ".join(cur))
    return _group(pieces, budget, count, sep=" ")


def _group(pieces: list[str], budget: int, count: TokenCounter, sep: str) -> list[str]:
    groups, cur = [], []
    for p in pieces:
        if cur and count(sep.join(cur + [p]), special=False) > budget:
            groups.append(sep.join(cur))
            cur = []
        cur.append(p)
    if cur:
        groups.append(sep.join(cur))
    return groups


def chunk_text(article_id: str, header: str, paragraphs: list[str], count: TokenCounter,
               status: str = "in_force", effective_from: str | None = None, id_suffix: str = "") -> list[Chunk]:
    if not paragraphs:
        return []
    budget = MAX_TOKENS - SAFETY - count(header + "\n")  # header + special tokens come out of the budget
    if budget < 64:
        raise ValueError(f"header too long for {article_id}: {header[:80]}")
    pieces: list[str] = []
    for p in paragraphs:
        pieces.extend(_split_long(p, budget, count) if count(p, special=False) > budget else [p])
    texts = _group(pieces, budget, count, sep="\n")
    chunks = []
    for i, text in enumerate(texts, 1):
        cid = f"{article_id}{id_suffix}" + (f"#{i}" if len(texts) > 1 else "")
        chunks.append(Chunk(cid, article_id, header, text, count(f"{header}\n{text}"), status, effective_from))
    return chunks
