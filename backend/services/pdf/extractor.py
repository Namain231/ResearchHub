from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from services.errors import PDFExtractionError
from services.types import ExtractionResult, PageText


class PyMuPDFExtractor:
    """Local PDF text extraction. No network calls."""

    def __init__(self, ocr_enabled: bool = False, tesseract_cmd: str = "") -> None:
        self.ocr_enabled = ocr_enabled
        self.tesseract_cmd = tesseract_cmd

    def extract(self, path: str) -> ExtractionResult:
        file_path = Path(path)
        if not file_path.is_file():
            raise PDFExtractionError("The stored PDF could not be found.")
        try:
            import fitz
        except ImportError as exc:
            raise PDFExtractionError("PyMuPDF is not installed.") from exc
        try:
            document = fitz.open(file_path)
        except Exception as exc:
            raise PDFExtractionError(f"The file could not be read as a PDF: {exc}") from exc
        try:
            if document.is_encrypted and not document.authenticate(""):
                raise PDFExtractionError(
                    "This PDF is encrypted. Remove the password locally and upload it again."
                )
            title = _metadata_title(document.metadata or {})
            pages = [
                PageText(page_number=number, text=page.get_text("text") or "")
                for number, page in enumerate(document, start=1)
            ]
            page_count = document.page_count
        finally:
            document.close()

        ocr_applied = False
        if self.ocr_enabled and not any(page.text.strip() for page in pages):
            pages = _ocr_pages(file_path, self.tesseract_cmd)
            ocr_applied = True
        return ExtractionResult(page_count=page_count, title=title, pages=pages, ocr_applied=ocr_applied)


def _metadata_title(metadata: dict) -> str:
    title = " ".join(str(metadata.get("title") or "").split())
    if title.lower() in {"", "untitled", "unknown"}:
        return ""
    return title[:500]


def resolve_tesseract_cmd(configured: str = "") -> str:
    """Find the local Tesseract binary. Never contacts an OCR service."""
    if configured and Path(configured).is_file():
        return configured
    found = shutil.which("tesseract")
    if found:
        return found
    if sys.platform == "win32":
        program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        program_files_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local_app = os.environ.get("LOCALAPPDATA", "")
        candidates = [
            Path(program_files) / "Tesseract-OCR" / "tesseract.exe",
            Path(program_files_x86) / "Tesseract-OCR" / "tesseract.exe",
        ]
        if local_app:
            candidates.append(Path(local_app) / "Programs" / "Tesseract-OCR" / "tesseract.exe")
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)
    return configured


def _ocr_pages(path: Path, tesseract_cmd: str = "") -> list[PageText]:
    try:
        import fitz
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise PDFExtractionError(
            "OCR is enabled but pytesseract and Pillow are not installed. "
            "Install backend/requirements-ocr.txt and the Tesseract binary, "
            "or upload a text-based PDF. ResearchHub will not use an online OCR service."
        ) from exc
    import io

    command = resolve_tesseract_cmd(tesseract_cmd)
    if command:
        pytesseract.pytesseract.tesseract_cmd = command

    pages: list[PageText] = []
    document = fitz.open(path)
    try:
        for number, page in enumerate(document, start=1):
            pixmap = page.get_pixmap(dpi=200)
            image = Image.open(io.BytesIO(pixmap.tobytes("png")))
            try:
                text = pytesseract.image_to_string(image) or ""
            except Exception as exc:
                raise PDFExtractionError(
                    f"Local OCR failed on page {number}. Check that the Tesseract binary is installed. ({exc})"
                ) from exc
            pages.append(PageText(page_number=number, text=text))
    finally:
        document.close()
    return pages
