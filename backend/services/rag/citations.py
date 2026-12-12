from __future__ import annotations

import re

from services.types import RetrievedChunk

_WHITESPACE = re.compile(r"\s+")


def make_excerpt(content: str, limit: int = 480) -> str:
    collapsed = _WHITESPACE.sub(" ", content).strip()
    if len(collapsed) <= limit:
        return collapsed
    return collapsed[: limit - 1].rstrip() + "…"


def citations_from_chunks(chunks: list[RetrievedChunk]) -> list[dict]:
    """Citations are copied from retrieved chunk metadata. Model text is ignored."""
    citations: list[dict] = []
    for chunk in chunks:
        citations.append(
            {
                "chunk_id": chunk.chunk_id,
                "document_id": chunk.document_id,
                "document_title": chunk.document_title,
                "page_number": int(chunk.page_number),
                "excerpt": make_excerpt(chunk.content),
                "score": round(float(chunk.score), 4),
            }
        )
    return citations


def select_chunks(chunks: list[RetrievedChunk], budget: int) -> list[RetrievedChunk]:
    """Drop duplicate passages and stop when the context budget is full.

    Input is expected in descending similarity order. Citations must be built
    from the returned list, which is exactly the text sent to the model.
    """
    selected: list[RetrievedChunk] = []
    seen: set[tuple[str, int, str]] = set()
    used = 0
    for chunk in chunks:
        fingerprint = (chunk.document_id, chunk.page_number, _WHITESPACE.sub(" ", chunk.content).strip())
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        remaining = budget - used
        if remaining <= 0:
            break
        if len(chunk.content) > remaining:
            if selected:
                break
            trimmed = chunk.content[:remaining].strip()
            if not trimmed:
                break
            selected.append(
                RetrievedChunk(
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    document_title=chunk.document_title,
                    page_number=chunk.page_number,
                    content=trimmed,
                    score=chunk.score,
                    metadata=chunk.metadata,
                )
            )
            break
        selected.append(chunk)
        used += len(chunk.content)
    return selected
