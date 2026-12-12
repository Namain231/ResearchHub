from __future__ import annotations

import re

from services.errors import SettingsValidationError

_MODEL_NAME = re.compile(r"^[\w.\-:/]+$")


def validate_settings_payload(data: dict, *, current: dict | None = None) -> dict:
    """Validate a settings patch. Unknown keys are ignored by the caller."""
    errors: dict[str, str] = {}
    cleaned: dict = {}
    current = current or {}

    if "llm_model" in data:
        cleaned["llm_model"] = _model_name(data.get("llm_model"), "llm_model", errors)
    if "embedding_model" in data:
        cleaned["embedding_model"] = _model_name(data.get("embedding_model"), "embedding_model", errors)

    if "chunk_size" in data:
        cleaned["chunk_size"] = _int_in(data.get("chunk_size"), "chunk_size", 200, 4000, errors)
    if "chunk_overlap" in data:
        cleaned["chunk_overlap"] = _int_in(data.get("chunk_overlap"), "chunk_overlap", 0, 1000, errors)
    if "retrieval_top_k" in data:
        cleaned["retrieval_top_k"] = _int_in(data.get("retrieval_top_k"), "retrieval_top_k", 1, 20, errors)
    if "max_tokens" in data:
        cleaned["max_tokens"] = _int_in(data.get("max_tokens"), "max_tokens", 64, 8192, errors)
    if "similarity_threshold" in data:
        cleaned["similarity_threshold"] = _float_in(
            data.get("similarity_threshold"), "similarity_threshold", 0.0, 1.0, errors
        )
    if "temperature" in data:
        cleaned["temperature"] = _float_in(data.get("temperature"), "temperature", 0.0, 2.0, errors)

    chunk_size = cleaned.get("chunk_size", current.get("chunk_size"))
    chunk_overlap = cleaned.get("chunk_overlap", current.get("chunk_overlap"))
    if (
        isinstance(chunk_size, int)
        and isinstance(chunk_overlap, int)
        and chunk_overlap >= chunk_size
        and "chunk_overlap" not in errors
        and "chunk_size" not in errors
    ):
        errors["chunk_overlap"] = "Chunk overlap must be smaller than chunk size."

    if errors:
        raise SettingsValidationError(errors)
    return cleaned


def _model_name(value: object, field: str, errors: dict[str, str]) -> str:
    text = str(value or "").strip()
    if not text or len(text) > 255 or not _MODEL_NAME.fullmatch(text):
        errors[field] = "Use a model name made of letters, numbers, and . _ : / -."
    return text


def _int_in(value: object, field: str, low: int, high: int, errors: dict[str, str]) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        errors[field] = f"Enter a whole number from {low} to {high}."
        return low
    if number < low or number > high:
        errors[field] = f"Enter a whole number from {low} to {high}."
    return number


def _float_in(value: object, field: str, low: float, high: float, errors: dict[str, str]) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        errors[field] = f"Enter a number from {low} to {high}."
        return low
    if number < low or number > high:
        errors[field] = f"Enter a number from {low} to {high}."
    return number
