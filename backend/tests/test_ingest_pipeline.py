from pathlib import Path

import fitz
import pytest

from services.errors import PDFExtractionError
from services.ingest_pipeline import IngestPipeline
from services.pdf.extractor import PyMuPDFExtractor
from services.types import IngestionSource
from tests.fakes import HashingEmbedder, MemoryStore
from tests.support import sample_config


def _sample(path: Path) -> None:
    document = fitz.open()
    document.new_page().insert_text((72, 72), "Alpha method improves accuracy by 12 percent over the baseline transformer.")
    document.new_page().insert_text((72, 72), "The authors list limited dataset size as the primary limitation.")
    document.save(path)
    document.close()


def test_ingestion_pipeline_keeps_page_numbers(tmp_path: Path):
    path = tmp_path / "paper.pdf"
    _sample(path)
    updates: list[dict] = []
    store = MemoryStore()

    def update(document_id: str, **fields) -> None:
        updates.append(fields)

    pipeline = IngestPipeline(PyMuPDFExtractor(), HashingEmbedder(), store, update)
    pipeline.run(
        IngestionSource("doc-1", str(path), "Paper", "paper.pdf"),
        sample_config(),
    )
    assert updates[-1]["status"] == "completed"
    assert {chunk.page_number for chunk in store.chunks} == {1, 2}
    assert all(len(chunk.embedding) == 384 for chunk in store.chunks)
    assert any(chunk.metadata["original_filename"] == "paper.pdf" for chunk in store.chunks)


def test_blank_pdf_fails_before_completion(tmp_path: Path):
    path = tmp_path / "blank.pdf"
    document = fitz.open()
    document.new_page()
    document.save(path)
    document.close()
    statuses: list[str] = []

    def update(document_id: str, **fields) -> None:
        if "status" in fields:
            statuses.append(fields["status"])

    pipeline = IngestPipeline(PyMuPDFExtractor(), HashingEmbedder(), MemoryStore(), update)
    with pytest.raises(PDFExtractionError, match="OCR"):
        pipeline.run(IngestionSource("doc-2", str(path), "Blank", "blank.pdf"), sample_config())
    assert "completed" not in statuses
