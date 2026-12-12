import pytest

from services.embeddings.math import assert_embedding_dimension
from services.embeddings.service import SentenceTransformerEmbedder
from services.errors import EmbeddingDimensionError, EmbeddingError


def test_dimension_mismatch_is_rejected():
    with pytest.raises(EmbeddingDimensionError):
        assert_embedding_dimension([[0.1, 0.2]], expected=384)


def test_loader_dimension_is_checked_before_encoding():
    class FakeModel:
        def get_sentence_embedding_dimension(self):
            return 768

        def encode(self, *args, **kwargs):
            raise AssertionError("encode should not run when the dimension is wrong")

    embedder = SentenceTransformerEmbedder("other-model", 384, loader=lambda name: FakeModel())
    with pytest.raises(EmbeddingError, match="768"):
        embedder.embed_query("hello")
