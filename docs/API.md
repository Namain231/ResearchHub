# API

Interactive schema: `http://127.0.0.1:8000/api/docs/` (Swagger assets come from `drf-spectacular-sidecar`, not a CDN). OpenAPI JSON: `/api/schema/`.

All unsafe methods require a CSRF token. `GET /api/health/` sets the `csrftoken` cookie. Send it back as `X-CSRFToken`. There is no user account. Any local process that can read the cookie can call the API. See `docs/PRIVACY.md`.

Errors use `{ "detail": "...", "errors": { } }`.

## Health

`GET /api/health/`

```json
{ "status": "ok", "service": "researchhub" }
```

Returns 503 when PostgreSQL is down. This is the process liveness check.

`GET /api/health/dependencies/`

Returns 200 even when a dependency is down. `status` is `ok` or `degraded`. Checks: `database`, `redis`, `ollama`, `embedding_model`. The embedding check looks at the local Hugging Face cache. It does not download weights. Responses do not include passwords or document text.

## Documents

`POST /api/documents/upload/` multipart field `files` (repeatable) or `file`.

`201` when at least one file is stored:

```json
{ "created": [Document], "rejected": [{ "filename": "a.pdf", "detail": "...", "existing_id": "uuid" }] }
```

`400` when every file is rejected. Validation checks the extension, a PDF-ish content type, size, and the `%PDF-` header. The stored name is a UUID. Duplicate SHA-256 content returns the existing id.

`GET /api/documents/?search=&status=&page=&page_size=`

`status` is a document status or `processing`. `file_path`, content hash, and stored filename are not in the JSON.

`GET /api/documents/stats/` → `{ "total", "completed", "processing", "failed" }`

`GET /api/documents/{id}/`

`GET /api/documents/{id}/status/`

`GET /api/documents/{id}/preview/` streams the PDF. Paths outside the storage directory are refused.

`DELETE /api/documents/{id}/` deletes the row, chunks, embeddings, and the file when it is inside storage.

`POST /api/documents/{id}/retry/` queues the document again. `409` if it is already queued.

`POST /api/documents/reindex/` queues every completed and failed document. `{ "queued": 3 }`

Document statuses: `uploaded`, `pending`, `extracting`, `chunking`, `embedding`, `indexing`, `completed`, `failed`. New uploads enter `pending`.

## Conversations

`GET /api/conversations/`

`POST /api/conversations/` `{ "title": "optional" }`

`GET /api/conversations/{id}/` includes messages in chronological order. Assistant messages include `citations` and `timings`.

`PATCH /api/conversations/{id}/` `{ "title": "New title" }`

`DELETE /api/conversations/{id}/`

## Chat

`POST /api/chat/`

```json
{
  "conversation_id": null,
  "question": "What limitation do the authors list?",
  "document_ids": []
}
```

An empty `document_ids` list searches every completed document. A non-empty list is the only scope. Unknown ids and documents that are not indexed return 400.

```json
{
  "conversation_id": "uuid",
  "user_message": Message,
  "message": Message,
  "timings": { "embed_ms": 1, "retrieve_ms": 2, "generate_ms": 3, "total_ms": 6 }
}
```

Citation objects:

```json
{
  "chunk_id": "uuid",
  "document_id": "uuid",
  "document_title": "Alpha Paper",
  "page_number": 2,
  "excerpt": "...",
  "score": 0.82
}
```

`score` is cosine similarity. If nothing passes the threshold, `message.content` is a fixed insufficient-context sentence, `citations` is empty, and Ollama is not called.

`POST /api/chat/stream/` returns `text/event-stream`:

```text
event: token
data: {"text": "The "}

event: done
data: {"conversation_id": "...", "user_message": {}, "message": {}, "timings": {}}

event: error
data: {"detail": "Ollama is not reachable at http://127.0.0.1:11434..."}
```

The `done` payload matches the non-streaming response. A dropped stream or an `error` event does not save an assistant message. The user message is saved once retrieval has succeeded.

Ollama failures return HTTP 503 on the non-streaming endpoint.

## Settings

`GET /api/settings/`

`PATCH /api/settings/` with any of `llm_model`, `embedding_model`, `chunk_size`, `chunk_overlap`, `retrieval_top_k`, `similarity_threshold`, `max_tokens`, `temperature`.

The response includes `reindex_required`, `reindex_reasons`, `embedding_dimension`, `ollama_base_url`, `ollama_is_local`, and `notes`. The Ollama URL is environment configuration and is not writable here.

`GET /api/settings/models/` lists Ollama tags and whether the embedding weights look cached.
