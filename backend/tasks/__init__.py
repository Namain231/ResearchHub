from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def enqueue_ingestion(document_id: str, generation: int) -> None:
    from django.utils import timezone

    from apps.documents.models import Document, DocumentStatus
    from tasks.ingestion import ingest_document

    try:
        ingest_document.delay(str(document_id), int(generation))
    except Exception as exc:
        logger.exception("Could not queue ingestion for %s", document_id)
        Document.objects.filter(pk=document_id, ingest_generation=generation).update(
            status=DocumentStatus.FAILED,
            error_message=(
                "Could not queue processing. Start Redis and the Celery worker, then retry. "
                f"({exc.__class__.__name__})"
            )[:2000],
            updated_at=timezone.now(),
        )
