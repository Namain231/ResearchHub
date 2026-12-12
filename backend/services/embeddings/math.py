from services.errors import EmbeddingDimensionError


def assert_embedding_dimension(vectors: list[list[float]], expected: int) -> None:
    if not vectors:
        raise EmbeddingDimensionError("The embedding model returned no vectors.")
    width = len(vectors[0])
    if width != expected:
        raise EmbeddingDimensionError(
            f"The embedding model returned dimension {width}, but this database expects {expected}. "
            "Use a model with the configured dimension, or change the vector column in a migration and reindex."
        )
    if any(len(vector) != width for vector in vectors):
        raise EmbeddingDimensionError("The embedding model returned vectors of inconsistent width.")


def l2_normalize(vector: list[float]) -> list[float]:
    norm = sum(value * value for value in vector) ** 0.5
    if norm == 0:
        return vector
    return [value / norm for value in vector]
