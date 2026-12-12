from __future__ import annotations

from typing import Protocol

from services.types import ChunkRecord, ExtractionResult, RetrievedChunk


class PDFExtractor(Protocol):
    def extract(self, path: str) -> ExtractionResult:
        """Extract page-numbered text. Must not call a network service."""


class EmbeddingService(Protocol):
    model_name: str
    expected_dimension: int

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Return one L2-normalized vector per text."""

    def embed_query(self, text: str) -> list[float]:
        """Return one L2-normalized query vector from the same model."""


class VectorStore(Protocol):
    def replace_chunks(self, document_id: str, chunks: list[ChunkRecord]) -> int:
        """Replace all chunks for a document. Must be idempotent."""

    def search(
        self,
        query_embedding: list[float],
        *,
        top_k: int,
        document_ids: list[str] | None,
        threshold: float,
    ) -> list[RetrievedChunk]:
        """Cosine similarity search. None means all completed documents."""

    def delete_document(self, document_id: str) -> None:
        """Remove vectors for a document. The document service also deletes the row."""


class LLMClient(Protocol):
    def generate(self, messages: list[dict], *, temperature: float, max_tokens: int) -> str:
        """Return a complete answer from the configured local model."""

    def stream(self, messages: list[dict], *, temperature: float, max_tokens: int):
        """Yield answer text fragments from the configured local model."""
