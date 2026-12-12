from services.rag.citations import citations_from_chunks, select_chunks
from services.types import RetrievedChunk


def _chunk(page: int, content: str, score: float = 0.8) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=f"c{page}",
        document_id="d1",
        document_title="Alpha Paper",
        page_number=page,
        content=content,
        score=score,
    )


def test_citations_copy_page_numbers_from_chunks():
    citations = citations_from_chunks([_chunk(2, "The authors list limited dataset size as the primary limitation.")])
    assert citations[0]["page_number"] == 2
    assert citations[0]["document_title"] == "Alpha Paper"
    assert "999" not in str(citations)


def test_duplicate_passages_are_dropped():
    first = _chunk(2, "Same passage about dataset size.", 0.9)
    duplicate = _chunk(2, "Same passage about dataset size.", 0.4)
    selected = select_chunks([first, duplicate], budget=1000)
    assert len(selected) == 1
    assert selected[0].score == 0.9
