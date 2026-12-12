from services.pdf.validation import safe_original_filename, validate_pdf_bytes


def test_rejects_non_pdf_extension():
    error = validate_pdf_bytes(
        filename="notes.txt",
        content_type="text/plain",
        header=b"%PDF-1.7",
        size=100,
        max_bytes=1000,
    )
    assert error


def test_rejects_missing_signature():
    error = validate_pdf_bytes(
        filename="paper.pdf",
        content_type="application/pdf",
        header=b"GIF89a12",
        size=100,
        max_bytes=1000,
    )
    assert error and "header" in error.lower()


def test_rejects_empty_and_oversize_files():
    assert validate_pdf_bytes(
        filename="paper.pdf", content_type="application/pdf", header=b"%PDF-1.4", size=0, max_bytes=1000
    )
    assert validate_pdf_bytes(
        filename="paper.pdf", content_type="application/pdf", header=b"%PDF-1.4", size=5000, max_bytes=1000
    )


def test_accepts_a_normal_pdf_header():
    assert (
        validate_pdf_bytes(
            filename="paper.pdf",
            content_type="application/octet-stream",
            header=b"%PDF-1.4",
            size=120,
            max_bytes=1000,
        )
        is None
    )


def test_filename_cannot_escape_the_storage_directory():
    assert safe_original_filename(r"..\..\windows\system32\evil.pdf") == "evil.pdf"
    assert safe_original_filename("../secret.pdf") == "secret.pdf"
    assert safe_original_filename("") == "document.pdf"
