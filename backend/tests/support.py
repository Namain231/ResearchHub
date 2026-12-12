from services.types import RuntimeConfig


def sample_config(**overrides) -> RuntimeConfig:
    values = dict(
        llm_model="llama3.2",
        embedding_model="sentence-transformers/all-MiniLM-L6-v2",
        embedding_dimension=384,
        chunk_size=1000,
        chunk_overlap=150,
        retrieval_top_k=5,
        similarity_threshold=0.3,
        max_tokens=256,
        temperature=0.2,
        ollama_base_url="http://127.0.0.1:11434",
        context_char_budget=4000,
    )
    values.update(overrides)
    return RuntimeConfig(**values)
