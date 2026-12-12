from pathlib import Path

import fitz
import pytest

from services.errors import PDFExtractionError
from services.pdf.extractor import PyMuPDFExtractor


def _write_sample(path: Path) -> None:
    document = fitz.open()
    first = document.new_page()
    first.insert_text((72, 72), "Alpha method improves accuracy by 12 percent over the baseline transformer.")
    second = document.new_page()
    second.insert_text((72, 72), "The authors list limited dataset size as the primary limitation.")
    document.save(path)
    document.close()


def test_extracts_text_with_page_numbers(tmp_path: Path):
    path = tmp_path / "paper.pdf"
    _write_sample(path)
    result = PyMuPDFExtractor().extract(str(path))
    assert result.page_count == 2
    assert "12 percent" in result.pages[0].text
    assert "limitation" in result.pages[1].text
    assert result.pages[1].page_number == 2


def test_malformed_pdf_is_rejected(tmp_path: Path):
    path = tmp_path / "bad.pdf"
    path.write_bytes(b"this is not a pdf")
    with pytest.raises(PDFExtractionError):
        PyMuPDFExtractor().extract(str(path))


def test_blank_pdf_has_no_text(tmp_path: Path):
    path = tmp_path / "blank.pdf"
    document = fitz.open()
    document.new_page()
    document.save(path)
    document.close()
    result = PyMuPDFExtractor().extract(str(path))
    assert not any(page.text.strip() for page in result.pages)
