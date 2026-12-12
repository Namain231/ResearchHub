from __future__ import annotations

import logging
from typing import Any, Callable

from services.embeddings.math import assert_embedding_dimension
from services.errors import EmbeddingError

logger = logging.getLogger(__name__)

ModelLoader = Callable[[str], Any]


def _load_sentence_transformer(model_name: str) -> Any:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise EmbeddingError(
            "sentence-transformers is not installed. Install backend/requirements.txt."
        ) from exc
    try:
        return SentenceTransformer(model_name)
    except Exception as exc:
        raise EmbeddingError(
            f"Could not load the local embedding model '{model_name}'. "
            "On first use this downloads weights from Hugging Face. "
            f"If you are offline, download the model once while online. ({exc})"
        ) from exc


class SentenceTransformerEmbedder:
    """Local embedding model. The loader is replaceable in tests.

    Instances share loaded models by name so a worker does not reload weights
    for every document. Changing the model name loads a different model.
    """

    _cache: dict[str, Any] = {}

    def __init__(
        self,
        model_name: str,
        expected_dimension: int,
        loader: ModelLoader | None = None,
    ) -> None:
        self.model_name = model_name
        self.expected_dimension = expected_dimension
        self._loader = loader or _load_sentence_transformer

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._model()
        try:
            encoded = model.encode(
                texts,
                batch_size=32,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        except EmbeddingError:
            raise
        except Exception as exc:
            raise EmbeddingError(f"Embedding generation failed: {exc}") from exc
        vectors = [_as_floats(row) for row in encoded]
        assert_embedding_dimension(vectors, self.expected_dimension)
        return vectors

    def embed_query(self, text: str) -> list[float]:
        vectors = self.embed_documents([text])
        return vectors[0]

    def _model(self) -> Any:
        cached = self._cache.get(self.model_name)
        if cached is not None:
            return cached
        model = self._loader(self.model_name)
        reported = int(model.get_sentence_embedding_dimension())
        if reported != self.expected_dimension:
            raise EmbeddingError(
                f"Model '{self.model_name}' reports dimension {reported}, "
                f"but EMBEDDING_DIMENSION is {self.expected_dimension}. "
                "The pgvector column is fixed at that width. Choose a compatible model "
                "or add a migration and reindex every document."
            )
        self._cache[self.model_name] = model
        logger.info("Loaded embedding model %s (%s dimensions)", self.model_name, reported)
        return model


def _as_floats(row: Any) -> list[float]:
    if hasattr(row, "tolist"):
        row = row.tolist()
    return [float(value) for value in row]
