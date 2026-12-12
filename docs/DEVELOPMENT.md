# Development

Python 3.12 and Node.js 20 are what this workspace used. The app code targets those runtimes.

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
cd ..
copy .env.example .env
```

`requirements-dev.txt` includes the runtime dependencies, including sentence-transformers and PyTorch. The first install is large.

Unit tests that do not load the embedding model can be installed without that stack. The commands in the repository README install the full file.

PostgreSQL and Redis for host-side Django:

```powershell
docker compose up -d postgres redis
cd backend
.\.venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

In another shell:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m celery -A config worker --loglevel=info --pool=solo --concurrency=1
```

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

Vite listens on `127.0.0.1:5173` and proxies `/api` to `127.0.0.1:8000`.

## Tests

```powershell
cd backend
.\.venv\Scripts\python -m pytest
cd ..\frontend
npm test
```

PostgreSQL integration tests are skipped when the database in `DATABASE_URL` is down. They are marked `postgres`. They create a Django test database, so the database user needs permission to create databases. The Compose Postgres user does.

`npm run e2e` is Playwright and expects the stack, a pulled Ollama model, and `frontend/e2e/fixtures/sample.pdf`. It is not part of `npm test`.

## Embedding probe

```powershell
python manage.py probe_embedding
```

This loads the configured model, downloads it on first use, and prints the dimension. It must be 384.

## Code map

- `apps/documents` upload, listing, preview, deletion
- `apps/conversations` conversation CRUD
- `apps/retrieval` chat and SSE
- `apps/common` settings, health, CSRF authentication
- `apps/inference` dependency and embedding commands
- `services/pdf` validation, extraction, cleaning, chunking
- `services/embeddings` local vectors
- `services/vector_store` pgvector
- `services/llm` Ollama
- `services/rag` prompts, citations, retrieval orchestration
- `services/ingest_pipeline.py` indexing orchestration
