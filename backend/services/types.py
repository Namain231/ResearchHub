from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RuntimeConfig:
    llm_model: str
    embedding_model: str
    embedding_dimension: int
    chunk_size: int
    chunk_overlap: int
    retrieval_top_k: int
    similarity_threshold: float
    max_tokens: int
    temperature: float
    ollama_base_url: str
    context_char_budget: int = 12000


@dataclass(frozen=True)
class PageText:
    page_number: int
    text: str


@dataclass(frozen=True)
class ExtractionResult:
    page_count: int
    title: str
    pages: list[PageText]
    ocr_applied: bool = False


@dataclass(frozen=True)
class ChunkDraft:
    content: str
    page_number: int
    chunk_index: int


@dataclass(frozen=True)
class IngestionSource:
    document_id: str
    path: str
    title: str
    original_filename: str


@dataclass(frozen=True)
class ChunkRecord:
    content: str
    page_number: int
    chunk_index: int
    embedding: list[float]
    metadata: dict


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_title: str
    page_number: int
    content: str
    score: float
    metadata: dict = field(default_factory=dict)
