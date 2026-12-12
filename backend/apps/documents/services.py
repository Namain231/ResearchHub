from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, Q

from apps.documents.models import PROCESSING_STATUSES, Document, DocumentStatus
from services.errors import DuplicateDocumentError, PDFValidationError, UnsafePathError
from services.pdf.validation import safe_original_filename, validate_pdf_bytes
from services.storage import allocate_pdf_path, ensure_inside, remove_stored_file
from tasks import enqueue_ingestion

logger = logging.getLogger(__name__)


def save_uploads(files: list) -> dict:
    if not files:
        raise PDFValidationError("No files were provided.")
    if len(files) > settings.MAX_UPLOAD_FILES:
        raise PDFValidationError(f"Upload at most {settings.MAX_UPLOAD_FILES} files at a time.")
    created: list[Document] = []
    rejected: list[dict] = []
    for uploaded in files:
        filename = safe_original_filename(getattr(uploaded, "name", "document.pdf"))
        try:
            created.append(_save_one(uploaded))
        except DuplicateDocumentError as exc:
            rejected.append(
                {"filename": filename, "detail": str(exc), "existing_id": exc.existing_id}
            )
        except PDFValidationError as exc:
            rejected.append({"filename": filename, "detail": str(exc)})
    return {"created": created, "rejected": rejected}


def _save_one(uploaded) -> Document:
    filename = safe_original_filename(getattr(uploaded, "name", "document.pdf"))
    content_type = getattr(uploaded, "content_type", "") or ""
    size = int(getattr(uploaded, "size", 0) or 0)
    header = uploaded.read(8)
    uploaded.seek(0)
    error = validate_pdf_bytes(
        filename=filename,
        content_type=content_type,
        header=header,
        size=size if size else len(header),
        max_bytes=settings.MAX_UPLOAD_BYTES,
    )
    if error:
        raise PDFValidationError(error)

    path, stored_filename = allocate_pdf_path(Path(settings.DOCUMENT_STORAGE_ROOT))
    digest = hashlib.sha256()
    written = 0
    try:
        with path.open("wb") as handle:
            for chunk in uploaded.chunks():
                written += len(chunk)
                if written > settings.MAX_UPLOAD_BYTES:
                    raise PDFValidationError(
                        f"The file is larger than {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
                    )
                digest.update(chunk)
                handle.write(chunk)
        if written <= 0:
            raise PDFValidationError("The file is empty.")
    except Exception:
        path.unlink(missing_ok=True)
        raise

    content_hash = digest.hexdigest()
    existing = Document.objects.filter(content_hash=content_hash).first()
    if existing:
        path.unlink(missing_ok=True)
        raise DuplicateDocumentError(str(existing.id), filename)

    try:
        with transaction.atomic():
            document = Document.objects.create(
                title=(Path(filename).stem or "Untitled document")[:500],
                original_filename=filename,
                stored_filename=stored_filename,
                file_path=str(path),
                content_hash=content_hash,
                file_size=written,
                mime_type="application/pdf",
                status=DocumentStatus.PENDING,
                ingest_generation=1,
            )
            document_id = str(document.id)
            generation = document.ingest_generation
            transaction.on_commit(lambda: enqueue_ingestion(document_id, generation))
    except IntegrityError:
        path.unlink(missing_ok=True)
        raced = Document.objects.filter(content_hash=content_hash).first()
        if raced:
            raise DuplicateDocumentError(str(raced.id), filename)
        raise
    return document


def queue_processing(document: Document) -> Document:
    document.ingest_generation += 1
    document.status = DocumentStatus.PENDING
    document.error_message = ""
    document.save(update_fields=["ingest_generation", "status", "error_message", "updated_at"])
    document_id = str(document.id)
    generation = document.ingest_generation
    transaction.on_commit(lambda: enqueue_ingestion(document_id, generation))
    return document


def reindex_documents() -> dict:
    queryset = Document.objects.filter(status__in=[DocumentStatus.COMPLETED, DocumentStatus.FAILED])
    queued = 0
    for document in queryset.iterator():
        queue_processing(document)
        queued += 1
    return {"queued": queued}


def delete_document(document: Document) -> dict:
    file_path = document.file_path
    stored_filename = document.stored_filename
    with transaction.atomic():
        document.delete()
    file_removed = False
    file_error = ""
    try:
        file_removed = remove_stored_file(Path(settings.DOCUMENT_STORAGE_ROOT), file_path)
    except UnsafePathError:
        file_error = "Database records were removed. The stored path was outside the storage directory and was not deleted."
        logger.error("Refused unsafe delete for stored file %s", stored_filename)
    except OSError as exc:
        file_error = "Database records were removed, but the PDF file could not be deleted from local storage."
        logger.error("Could not delete %s (%s)", stored_filename, exc.__class__.__name__)
    return {"deleted": True, "file_removed": file_removed, "detail": file_error}


def preview_path(document: Document) -> Path:
    return ensure_inside(Path(settings.DOCUMENT_STORAGE_ROOT), Path(document.file_path))


def filter_documents(search: str, status: str):
    queryset = Document.objects.all()
    if search:
        queryset = queryset.filter(Q(title__icontains=search) | Q(original_filename__icontains=search))
    if status == "processing":
        queryset = queryset.filter(status__in=PROCESSING_STATUSES)
    elif status:
        queryset = queryset.filter(status=status)
    return queryset


def document_stats() -> dict:
    grouped = Document.objects.values("status").annotate(total=Count("id"))
    counts = {row["status"]: row["total"] for row in grouped}
    return {
        "total": sum(counts.values()),
        "completed": counts.get(DocumentStatus.COMPLETED, 0),
        "processing": sum(counts.get(status, 0) for status in PROCESSING_STATUSES),
        "failed": counts.get(DocumentStatus.FAILED, 0),
    }
