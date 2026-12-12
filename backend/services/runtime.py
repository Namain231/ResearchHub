from __future__ import annotations

from django.conf import settings

from services.types import RuntimeConfig


def get_runtime_config() -> RuntimeConfig:
    from apps.common.models import AppSettings

    row = AppSettings.load()
    return RuntimeConfig(
        llm_model=row.llm_model,
        embedding_model=row.embedding_model,
        embedding_dimension=settings.EMBEDDING_DIMENSION,
        chunk_size=row.chunk_size,
        chunk_overlap=row.chunk_overlap,
        retrieval_top_k=row.retrieval_top_k,
        similarity_threshold=row.similarity_threshold,
        max_tokens=row.max_tokens,
        temperature=row.temperature,
        ollama_base_url=settings.OLLAMA_BASE_URL,
        context_char_budget=settings.CONTEXT_CHAR_BUDGET,
    )
