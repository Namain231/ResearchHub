import math
import re
import hashlib


class HashingEmbedder:
    """Deterministic stand-in. Not used by the running application."""

    def __init__(self, dimension: int = 384) -> None:
        self.dimension = dimension
        self.expected_dimension = dimension
        self.model_name = "test-hashing-embedder"

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        tokens = re.findall(r"[a-z0-9]+", text.lower()) or ["empty"]
        for token in tokens:
            bucket = int(hashlib.sha256(token.encode("utf-8")).hexdigest(), 16) % self.dimension
            vector[bucket] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


class FakeLLM:
    def __init__(self, text: str = "See page 999 of the imaginary paper.") -> None:
        self.text = text
        self.calls = 0

    def generate(self, messages, *, temperature: float, max_tokens: int) -> str:
        self.calls += 1
        return self.text

    def stream(self, messages, *, temperature: float, max_tokens: int):
        self.calls += 1
        yield self.text


class MemoryStore:
    def __init__(self) -> None:
        self.chunks = []
        self.searches = []

    def replace_chunks(self, document_id: str, chunks) -> int:
        self.chunks = list(chunks)
        return len(self.chunks)

    def search(self, query_embedding, *, top_k, document_ids, threshold):
        self.searches.append({"top_k": top_k, "document_ids": document_ids, "threshold": threshold})
        return []

    def delete_document(self, document_id: str) -> None:
        self.chunks = []
