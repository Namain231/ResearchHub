from __future__ import annotations

import logging

from django.db import connection, transaction

from services.types import ChunkRecord, RetrievedChunk

logger = logging.getLogger(__name__)

_EF_SEARCH = 80


class PgVectorStore:
    """pgvector cosine search. Similarity is 1 - cosine distance.

    HNSW with vector_cosine_ops matches this distance. ef_search is set per
    query so recall can be tuned without rebuilding the index.
    """

    def replace_chunks(self, document_id: str, chunks: list[ChunkRecord]) -> int:
        from apps.documents.models import Document, DocumentChunk

        with transaction.atomic():
            document = Document.objects.select_for_update().get(pk=document_id)
            DocumentChunk.objects.filter(document=document).delete()
            rows = [
                DocumentChunk(
                    document=document,
                    content=chunk.content,
                    page_number=chunk.page_number,
                    chunk_index=chunk.chunk_index,
                    embedding=chunk.embedding,
                    metadata=chunk.metadata,
                )
                for chunk in chunks
            ]
            DocumentChunk.objects.bulk_create(rows, batch_size=200)
        return len(rows)

    def search(
        self,
        query_embedding: list[float],
        *,
        top_k: int,
        document_ids: list[str] | None,
        threshold: float,
    ) -> list[RetrievedChunk]:
        from pgvector.django import CosineDistance

        from apps.documents.models import DocumentChunk, DocumentStatus

        max_distance = 1.0 - float(threshold)
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SET LOCAL hnsw.ef_search = %s", [_EF_SEARCH])
            queryset = DocumentChunk.objects.select_related("document").filter(
                document__status=DocumentStatus.COMPLETED
            )
            if document_ids is not None:
                queryset = queryset.filter(document_id__in=document_ids)
            queryset = (
                queryset.annotate(distance=CosineDistance("embedding", query_embedding))
                .filter(distance__lte=max_distance)
                .order_by("distance")[:top_k]
            )
            rows = list(queryset)
        results: list[RetrievedChunk] = []
        for row in rows:
            distance = float(row.distance)
            results.append(
                RetrievedChunk(
                    chunk_id=str(row.id),
                    document_id=str(row.document_id),
                    document_title=row.document.title,
                    page_number=row.page_number,
                    content=row.content,
                    score=max(0.0, 1.0 - distance),
                    metadata=row.metadata or {},
                )
            )
        return results

    def delete_document(self, document_id: str) -> None:
        from apps.documents.models import DocumentChunk

        deleted, _ = DocumentChunk.objects.filter(document_id=document_id).delete()
        logger.info("Deleted %s chunks for document %s", deleted, document_id)


def embedding_cache_present(model_name: str) -> bool:
    """True when a local cache directory for the model already exists.

    This does not contact Hugging Face.
    """
    import os
    from pathlib import Path

    folder = "models--" + model_name.replace("/", "--")
    underscore = model_name.replace("/", "_")
    candidates: list[Path] = [
        Path.home() / ".cache" / "huggingface" / "hub" / folder,
        Path.home() / ".cache" / "torch" / "sentence_transformers" / underscore,
    ]
    hf_home = os.environ.get("HF_HOME", "").strip()
    if hf_home:
        candidates.append(Path(hf_home) / "hub" / folder)
    st_home = os.environ.get("SENTENCE_TRANSFORMERS_HOME", "").strip()
    if st_home:
        candidates.append(Path(st_home) / underscore)
    return any(path.exists() for path in candidates)

