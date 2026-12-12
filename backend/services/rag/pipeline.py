from __future__ import annotations

import time
from dataclasses import dataclass, field

from services.embeddings.math import assert_embedding_dimension
from services.errors import RetrievalError
from services.interfaces import EmbeddingService, LLMClient, VectorStore
from services.rag.citations import citations_from_chunks, select_chunks
from services.rag.prompts import (
    INSUFFICIENT_CONTEXT_MESSAGE,
    build_chat_messages,
    render_context_block,
)
from services.types import RetrievedChunk, RuntimeConfig


@dataclass
class Preparation:
    insufficient: bool
    answer: str | None
    citations: list[dict]
    messages: list[dict]
    timings: dict[str, int] = field(default_factory=dict)
    chunks: list[RetrievedChunk] = field(default_factory=list)


class RAGPipeline:
    """Orchestrates independent embedder, vector store, and LLM clients.

    Citations are attached from retrieval results. The LLM is not asked to
    invent them, and it is not called when nothing relevant was retrieved.
    """

    def __init__(self, embedder: EmbeddingService, store: VectorStore, llm: LLMClient | None = None) -> None:
        self.embedder = embedder
        self.store = store
        self.llm = llm

    def prepare(
        self,
        question: str,
        *,
        document_ids: list[str] | None,
        history: list[tuple[str, str]],
        config: RuntimeConfig,
    ) -> Preparation:
        started = time.perf_counter()
        try:
            vector = self.embedder.embed_query(question)
        except Exception as exc:
            raise RetrievalError(str(exc)) from exc
        assert_embedding_dimension([vector], config.embedding_dimension)
        embed_ms = _elapsed_ms(started)

        retrieve_started = time.perf_counter()
        try:
            found = self.store.search(
                vector,
                top_k=config.retrieval_top_k,
                document_ids=document_ids,
                threshold=config.similarity_threshold,
            )
        except Exception as exc:
            raise RetrievalError(f"Vector search failed: {exc}") from exc
        retrieve_ms = _elapsed_ms(retrieve_started)
        selected = select_chunks(found, config.context_char_budget)
        timings = {"embed_ms": embed_ms, "retrieve_ms": retrieve_ms}
        if not selected:
            return Preparation(
                insufficient=True,
                answer=INSUFFICIENT_CONTEXT_MESSAGE,
                citations=[],
                messages=[],
                timings=timings,
                chunks=[],
            )
        context = render_context_block(
            [
                (index, chunk.document_title, chunk.page_number, chunk.content)
                for index, chunk in enumerate(selected, start=1)
            ]
        )
        messages = build_chat_messages(history=history, question=question, context=context)
        return Preparation(
            insufficient=False,
            answer=None,
            citations=citations_from_chunks(selected),
            messages=messages,
            timings=timings,
            chunks=selected,
        )

    def generate(self, preparation: Preparation, *, config: RuntimeConfig) -> str:
        if preparation.insufficient:
            return preparation.answer or INSUFFICIENT_CONTEXT_MESSAGE
        if self.llm is None:
            raise RetrievalError("No local language model client is configured.")
        return self.llm.generate(
            preparation.messages,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
        )


def _elapsed_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)
