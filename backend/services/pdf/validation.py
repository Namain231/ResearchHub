from __future__ import annotations

from services.errors import PDFValidationError

_ALLOWED_TYPES = {"", "application/pdf", "application/x-pdf", "application/octet-stream"}


def safe_original_filename(name: str) -> str:
    cleaned = str(name or "").replace("\\", "/").replace("\x00", "")
    base = cleaned.split("/")[-1].strip()
    if base in {"", ".", ".."}:
        return "document.pdf"
    return base[:255]


def validate_pdf_bytes(
    *,
    filename: str,
    content_type: str,
    header: bytes,
    size: int,
    max_bytes: int,
) -> str | None:
    """Return an error message, or None when the upload looks like a PDF."""
    safe_name = safe_original_filename(filename)
    if not safe_name.lower().endswith(".pdf"):
        return "Only PDF files can be uploaded."
    mime = (content_type or "").split(";")[0].strip().lower()
    if mime not in _ALLOWED_TYPES:
        return f"Unsupported content type '{mime}'. Upload a PDF."
    if size <= 0:
        return "The file is empty."
    if size > max_bytes:
        limit_mb = max(1, max_bytes // (1024 * 1024))
        return f"The file is larger than the {limit_mb} MB limit."
    if not header.startswith(b"%PDF-"):
        return "The file is not a PDF. The %PDF header is missing."
    return None


def ensure_pdf_header(header: bytes) -> None:
    if not header.startswith(b"%PDF-"):
        raise PDFValidationError("The file is not a PDF. The %PDF header is missing.")
