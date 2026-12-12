from services.pdf.chunking import chunk_pages
from services.types import PageText


def test_page_numbers_survive_splitting():
    pages = [
        PageText(1, "Sentence one. " * 200),
        PageText(2, "The limitation is dataset size and compute budget for the second page."),
    ]
    chunks = chunk_pages(pages, chunk_size=500, chunk_overlap=50)
    assert chunks
    assert any(chunk.page_number == 1 for chunk in chunks)
    assert any(chunk.page_number == 2 and "limitation" in chunk.content for chunk in chunks)
    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))
    assert all(len(chunk.content) <= 500 for chunk in chunks)


def test_short_pages_are_not_indexed_as_chunks():
    chunks = chunk_pages([PageText(1, "   "), PageText(2, "No")], chunk_size=200, chunk_overlap=20)
    assert chunks == []
