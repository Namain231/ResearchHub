from __future__ import annotations

import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="tasks.ingest_document", ignore_result=True)
def ingest_document(document_id: str, generation: int) -> None:
    from services.ingestion import run_ingestion

    logger.info("Ingesting document %s generation %s", document_id, generation)
    run_ingestion(document_id, generation)
