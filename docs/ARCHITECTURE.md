# Architecture

ResearchHub is a modular monolith. One Django process serves the API, one Celery worker indexes documents, and the React app is a separate static frontend. Embedding, retrieval, PDF extraction, and LLM inference are separate Python services with their own interfaces in `backend/services/interfaces.py`. The RAG pipeline receives those services as arguments and does not import a cloud SDK.

## Request path

1. The browser talks only to the local API (`/api/...`), same-origin through the Vite proxy or nginx.
2. Document uploads are validated, stored under `storage/uploads` with a generated filename, and queued on Redis.
3. The worker extracts text with PyMuPDF, chunks each page, embeds with sentence-transformers, and writes pgvector rows.
4. A question is embedded with the same model, searched with cosine distance, and sent to local Ollama with the retrieved excerpts.
5. Citations are copied from the retrieved rows. The model is not asked to invent page numbers, and it is not called when nothing passes the similarity threshold.

## Why these boundaries

| Service | Module | Replace by |
| --- | --- | --- |
| PDF extraction | `services/pdf/extractor.py` | Another local extractor implementing `extract(path)` |
| Chunking | `services/pdf/chunking.py` | Another splitter that returns page-numbered drafts |
| Embeddings | `services/embeddings/service.py` | Another local model with the same vector width |
| Vector search | `services/vector_store/store.py` | Another store with `replace_chunks` and `search` |
| LLM | `services/llm/ollama.py` | Another local runtime with `generate` and `stream` |
| Orchestration | `services/rag/pipeline.py`, `services/ingest_pipeline.py` | Stays, as long as the interfaces hold |

LangChain is used only for `RecursiveCharacterTextSplitter` (`langchain-text-splitters`). Prompt construction, retrieval, and generation are application code so a LangChain upgrade cannot rewrite the citation path.

## Vector index

The chunk embedding column is `vector(384)` because `sentence-transformers/all-MiniLM-L6-v2` outputs 384 dimensions. `SentenceTransformerEmbedder` checks `get_sentence_embedding_dimension()` before encoding. A model with another width fails indexing instead of writing incompatible vectors.

The HNSW index uses `vector_cosine_ops` (`m=16`, `ef_construction=64`). Queries set `hnsw.ef_search=80`. HNSW fits a personal library: it does not need the training step IVFFlat requires, and recall stays stable as papers are added. The cost is extra memory and a slower first build, which is acceptable up to the low hundreds of thousands of chunks. Cosine similarity is `1 - cosine distance` everywhere.

Changing `EMBEDDING_DIMENSION` without a migration will not work. The setting is checked at startup and must stay 384 unless the column is migrated and every document is reindexed.

## Page numbers

Text is split per page. A chunk never spans two pages, so the stored page number is the page the passage came from. Overlap stays inside the page. Empty and near-empty pages are skipped. This is less context across page boundaries and more reliable citations.

## Ingestion races

Each queue increments `ingest_generation`. Status updates and the failure flag only write rows that still have that generation, so a retry does not let an older task mark the document failed.

## Streaming

`POST /api/chat/stream/` emits Server-Sent Events (`token`, `done`, `error`). The assistant message is inserted only after the model finishes. An error event does not insert a partial answer. If retrieval finds nothing, the API returns a fixed insufficient-context message and does not call Ollama.

## Processes

| Process | Role |
| --- | --- |
| Django (gunicorn in Docker, `runserver` in local dev) | HTTP API, CSRF, file serving |
| Celery worker, concurrency 1 | PDF ingestion. One process keeps the embedding model in memory |
| PostgreSQL + pgvector | Documents, chats, vectors |
| Redis | Celery broker only. Task results are not stored |
| Ollama on the host | Token generation. Containers use `host.docker.internal` |

Docker publishes the web ports on `127.0.0.1` only. Inside the container, gunicorn binds `0.0.0.0` so nginx and the Docker network can reach it. Postgres and Redis are published on `127.0.0.1` for host-side development. `docker-compose.isolated.yml` removes those published ports. That does not disable outbound internet from the containers.
