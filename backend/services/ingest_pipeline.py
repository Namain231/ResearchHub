from __future__ import annotations

import time
from pathlib import Path

from services.errors import EmbeddingError, PDFExtractionError, ResearchHubError
from services.pdf.chunking import chunk_pages
from services.types import ChunkRecord, IngestionSource, RuntimeConfig


class IngestPipeline:
    """Extract, chunk, embed, and store. Each dependency is injected."""

    def __init__(self, extractor, embedder, store, update) -> None:
        self.extractor = extractor
        self.embedder = embedder
        self.store = store
        self.update = update

    def run(self, source: IngestionSource, config: RuntimeConfig) -> None:
        started = time.perf_counter()
        self.update(source.document_id, status="extracting", error_message="")
        extract_started = time.perf_counter()
        extracted = self.extractor.extract(source.path)
        extract_ms = _elapsed(extract_started)
        if extracted.page_count <= 0:
            raise PDFExtractionError("The PDF has no pages.")

        fields = {"page_count": extracted.page_count}
        if extracted.title:
            fields["title"] = extracted.title
        self.update(source.document_id, **fields)

        self.update(source.document_id, status="chunking")
        chunk_started = time.perf_counter()
        drafts = chunk_pages(
            extracted.pages,
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
        )
        chunk_ms = _elapsed(chunk_started)
        if not drafts:
            raise PDFExtractionError(
                "No extractable text was found. Scanned PDFs need OCR. "
                "Enable local Tesseract with OCR_ENABLED=true, or upload a text-based PDF. "
                "This file was not sent to an online OCR service."
            )

        self.update(source.document_id, status="embedding")
        embed_started = time.perf_counter()
        try:
            vectors = self.embedder.embed_documents([draft.content for draft in drafts])
        except ResearchHubError:
            raise
        except Exception as exc:
            raise EmbeddingError(f"Embedding generation failed: {exc}") from exc
        embed_ms = _elapsed(embed_started)

        self.update(source.document_id, status="indexing")
        index_started = time.perf_counter()
        records = [
            ChunkRecord(
                content=draft.content,
                page_number=draft.page_number,
                chunk_index=draft.chunk_index,
                embedding=vector,
                metadata={
                    "document_id": source.document_id,
                    "title": extracted.title or source.title,
                    "original_filename": source.original_filename,
                    "page_number": draft.page_number,
                    "chunk_index": draft.chunk_index,
                },
            )
            for draft, vector in zip(drafts, vectors, strict=True)
        ]
        stored = self.store.replace_chunks(source.document_id, records)
        index_ms = _elapsed(index_started)
        self.update(
            source.document_id,
            status="completed",
            error_message="",
            embedding_model=self.embedder.model_name,
            indexed_chunk_size=config.chunk_size,
            indexed_chunk_overlap=config.chunk_overlap,
            chunk_count=stored,
            page_count=extracted.page_count,
            processing_stats={
                "extract_ms": extract_ms,
                "chunk_ms": chunk_ms,
                "embed_ms": embed_ms,
                "index_ms": index_ms,
                "total_ms": _elapsed(started),
                "ocr_applied": extracted.ocr_applied,
                "chunk_count": stored,
            },
        )


def _elapsed(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)


def source_from_path(document_id: str, path: Path, title: str, original_filename: str) -> IngestionSource:
    return IngestionSource(
        document_id=document_id,
        path=str(path),
        title=title,
        original_filename=original_filename,
    )
