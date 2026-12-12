from __future__ import annotations

from django.conf import settings

from services.embeddings.service import SentenceTransformerEmbedder
from services.llm.ollama import OllamaClient
from services.pdf.extractor import PyMuPDFExtractor
from services.rag.pipeline import RAGPipeline
from services.types import RuntimeConfig
from services.vector_store.store import PgVectorStore


def build_extractor() -> PyMuPDFExtractor:
    return PyMuPDFExtractor(
        ocr_enabled=settings.OCR_ENABLED,
        tesseract_cmd=getattr(settings, "TESSERACT_CMD", ""),
    )


def build_embedder(config: RuntimeConfig) -> SentenceTransformerEmbedder:
    return SentenceTransformerEmbedder(config.embedding_model, config.embedding_dimension)


def build_vector_store() -> PgVectorStore:
    return PgVectorStore()


def build_llm(config: RuntimeConfig) -> OllamaClient:
    return OllamaClient(config.ollama_base_url, config.llm_model)


def build_rag_pipeline(config: RuntimeConfig, *, embedder=None, llm=None) -> RAGPipeline:
    return RAGPipeline(
        embedder=embedder or build_embedder(config),
        store=build_vector_store(),
        llm=llm if llm is not None else build_llm(config),
    )
