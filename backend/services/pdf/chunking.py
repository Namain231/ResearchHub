from __future__ import annotations

from langchain_text_splitters import RecursiveCharacterTextSplitter

from services.pdf.cleaning import clean_text
from services.types import ChunkDraft, PageText

_MIN_CHUNK_CHARS = 15


def chunk_pages(pages: list[PageText], *, chunk_size: int, chunk_overlap: int) -> list[ChunkDraft]:
    """Split each page on its own so a chunk has one reliable page number.

    Cross-page chunks make citations ambiguous. Overlap stays inside the page.
    """
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size.")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", "; ", " ", ""],
    )
    drafts: list[ChunkDraft] = []
    index = 0
    for page in pages:
        cleaned = clean_text(page.text)
        if len(cleaned) < _MIN_CHUNK_CHARS:
            continue
        for piece in splitter.split_text(cleaned):
            piece = piece.strip()
            if len(piece) < _MIN_CHUNK_CHARS:
                continue
            drafts.append(ChunkDraft(content=piece, page_number=page.page_number, chunk_index=index))
            index += 1
    return drafts
