from __future__ import annotations

from django.conf import settings
from django.db.models import Q
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.models import AppSettings
from apps.documents.models import Document, DocumentStatus
from services.llm.ollama import ollama_host_is_local
from services.settings_validation import validate_settings_payload

_NOTES = [
    "Chunk size, chunk overlap, and the embedding model apply the next time a document is indexed.",
    "Changing the embedding model does not rewrite existing vectors until you reindex.",
    "The embedding model must output the configured dimension or indexing fails.",
    "The Ollama URL is read from the environment. It is not edited from this screen.",
]


def reindex_reasons(row: AppSettings) -> list[str]:
    completed = Document.objects.filter(status=DocumentStatus.COMPLETED)
    reasons: list[str] = []
    model_mismatch = completed.exclude(embedding_model=row.embedding_model).count()
    if model_mismatch:
        reasons.append(f"{model_mismatch} indexed document(s) used a different embedding model.")
    chunk_mismatch = completed.filter(
        ~Q(indexed_chunk_size=row.chunk_size, indexed_chunk_overlap=row.chunk_overlap)
        | Q(indexed_chunk_size__isnull=True)
        | Q(indexed_chunk_overlap__isnull=True)
    ).count()
    if chunk_mismatch:
        reasons.append(f"{chunk_mismatch} indexed document(s) used a different chunk size or overlap.")
    return reasons


def settings_payload(row: AppSettings) -> dict:
    reasons = reindex_reasons(row)
    return {
        "llm_model": row.llm_model,
        "embedding_model": row.embedding_model,
        "chunk_size": row.chunk_size,
        "chunk_overlap": row.chunk_overlap,
        "retrieval_top_k": row.retrieval_top_k,
        "similarity_threshold": row.similarity_threshold,
        "max_tokens": row.max_tokens,
        "temperature": row.temperature,
        "embedding_dimension": settings.EMBEDDING_DIMENSION,
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "ollama_is_local": ollama_host_is_local(settings.OLLAMA_BASE_URL),
        "reindex_required": bool(reasons),
        "reindex_reasons": reasons,
        "notes": _NOTES,
    }


class SettingsView(APIView):
    def get(self, _request):
        return Response(settings_payload(AppSettings.load()))

    def patch(self, request):
        row = AppSettings.load()
        cleaned = validate_settings_payload(
            request.data,
            current={"chunk_size": row.chunk_size, "chunk_overlap": row.chunk_overlap},
        )
        for key, value in cleaned.items():
            setattr(row, key, value)
        if cleaned:
            row.save()
        return Response(settings_payload(AppSettings.load()))
