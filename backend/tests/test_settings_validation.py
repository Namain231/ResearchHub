import pytest

from services.errors import SettingsValidationError
from services.settings_validation import validate_settings_payload


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(SettingsValidationError) as exc:
        validate_settings_payload({"chunk_size": 200, "chunk_overlap": 200})
    assert "chunk_overlap" in exc.value.errors


def test_partial_update_uses_the_current_chunk_size():
    with pytest.raises(SettingsValidationError):
        validate_settings_payload({"chunk_overlap": 900}, current={"chunk_size": 500, "chunk_overlap": 50})


def test_accepts_a_normal_patch():
    cleaned = validate_settings_payload(
        {
            "llm_model": "llama3.2",
            "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
            "retrieval_top_k": 5,
            "similarity_threshold": 0.3,
            "temperature": 0.2,
            "max_tokens": 512,
        }
    )
    assert cleaned["llm_model"] == "llama3.2"
    assert cleaned["max_tokens"] == 512
