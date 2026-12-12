from __future__ import annotations

import logging

from django.utils import timezone

from services.errors import IngestionSuperseded, ResearchHubError
from services.ingest_pipeline import IngestPipeline
from services.types import IngestionSource

logger = logging.getLogger(__name__)


def run_ingestion(document_id: str, generation: int, embedder=None) -> None:
    from apps.documents.models import Document
    from services.runtime import get_runtime_config
    from services.wiring import build_embedder, build_extractor, build_vector_store

    document = Document.objects.get(pk=document_id)
    if document.ingest_generation != generation:
        logger.info("Skipping stale ingestion for %s", document_id)
        return
    config = get_runtime_config()
    pipeline = IngestPipeline(
        extractor=build_extractor(),
        embedder=embedder or build_embedder(config),
        store=build_vector_store(),
        update=_update_factory(generation),
    )
    source = IngestionSource(
        document_id=str(document.id),
        path=document.file_path,
        title=document.title,
        original_filename=document.original_filename,
    )
    try:
        pipeline.run(source, config)
    except IngestionSuperseded:
        logger.info("Ingestion superseded for %s", document_id)
    except ResearchHubError as exc:
        _mark_failed(document_id, generation, str(exc))
    except Exception:
        logger.exception("Ingestion failed for %s", document_id)
        _mark_failed(document_id, generation, "Ingestion failed. See the server log for the exception type.")


def _update_factory(generation: int):
    from apps.documents.models import Document

    def update(document_id: str, **fields) -> None:
        if fields.get("status") == "completed":
            fields["processed_at"] = timezone.now()
            fields["error_message"] = ""
        fields["updated_at"] = timezone.now()
        updated = Document.objects.filter(pk=document_id, ingest_generation=generation).update(**fields)
        if updated == 0:
            raise IngestionSuperseded()

    return update


def _mark_failed(document_id: str, generation: int, message: str) -> None:
    from apps.documents.models import Document, DocumentStatus

    Document.objects.filter(pk=document_id, ingest_generation=generation).update(
        status=DocumentStatus.FAILED,
        error_message=message[:2000],
        updated_at=timezone.now(),
    )
