from services.rag.pipeline import RAGPipeline
from services.types import RetrievedChunk
from tests.fakes import FakeLLM, HashingEmbedder, MemoryStore
from tests.support import sample_config


def test_citations_come_from_retrieval_not_the_model():
    chunk = RetrievedChunk(
        chunk_id="c2",
        document_id="d1",
        document_title="Alpha Paper",
        page_number=2,
        content="The authors list limited dataset size as the primary limitation.",
        score=0.91,
    )

    class Store(MemoryStore):
        def search(self, query_embedding, *, top_k, document_ids, threshold):
            self.searches.append(document_ids)
            return [chunk]

    llm = FakeLLM()
    store = Store()
    pipeline = RAGPipeline(HashingEmbedder(), store, llm)
    preparation = pipeline.prepare(
        "What limitation do the authors list?",
        document_ids=["d1"],
        history=[],
        config=sample_config(),
    )
    answer = pipeline.generate(preparation, config=sample_config())
    assert preparation.citations[0]["page_number"] == 2
    assert preparation.citations[0]["document_title"] == "Alpha Paper"
    assert "999" in answer
    assert "999" not in str(preparation.citations)
    assert store.searches == [["d1"]]
    assert llm.calls == 1


def test_insufficient_context_does_not_call_the_model():
    llm = FakeLLM()
    pipeline = RAGPipeline(HashingEmbedder(), MemoryStore(), llm)
    preparation = pipeline.prepare("What is the method?", document_ids=None, history=[], config=sample_config())
    answer = pipeline.generate(preparation, config=sample_config())
    assert preparation.insufficient
    assert preparation.citations == []
    assert "do not contain enough" in answer
    assert llm.calls == 0
