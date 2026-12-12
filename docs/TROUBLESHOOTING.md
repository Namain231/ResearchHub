# Troubleshooting

## PostgreSQL connection failures

`DATABASE_URL` for `manage.py` on the host must use `127.0.0.1`. Inside Compose it must use the hostname `postgres`. The Compose file overrides this for the backend and worker. If port 5432 is already taken, stop the other server or change the published port and the host URL together.

The database user must be allowed to `CREATE EXTENSION vector`. The `pgvector/pgvector` image can. A plain Postgres image cannot until you install pgvector.

## pgvector extension missing

`GET /api/health/dependencies/` reports it. Migrations run `CREATE EXTENSION IF NOT EXISTS vector`. If that fails, the database image is not the pgvector image or the user is not a superuser.

## Redis connection failures

The default password is `researchhub-local`. The URL is `redis://:researchhub-local@127.0.0.1:6379/0`. A password mismatch looks like a connection error. Uploads still save the file and then mark the document failed if the broker cannot be reached. Start Redis and use Retry.

## Celery worker not running

Documents stay `pending`. From `backend`, with the virtual environment activated:

```powershell
python -m celery -A config worker --loglevel=info --pool=solo --concurrency=1
```

Use `python -m celery`, not the `celery` launcher. On Windows the launcher often exits with `Access is denied` when the project path contains a space, and running PowerShell as administrator does not change that. The default prefork pool hits the same message (`WinError 5`) when it tries to spawn a child process. `--pool=solo` runs the job in the worker process. Settings do this automatically on Windows; the flag keeps an explicit command from overriding it.

Celery 5.7 refuses `redis` older than 6.1. `requirements.txt` pins `redis>=6.1,<7`. A startup line that says `Redis transport requires redis-py versions 6.1.0 or later` means the environment still has 5.x: `pip install "redis>=6.1,<7"`.

PowerShell prints Celery's log on stderr as a red `NativeCommandError`. Read the text after `CRITICAL`. That is the real failure. It is not a Windows permission error.

In Compose the `worker` service starts Celery on Linux, where prefork is fine. Concurrency is 1 so the embedding model is not loaded twice.

## Ollama unavailable or model missing

The chat API returns 503 with the Ollama URL and, when the daemon is up but the model is absent, `ollama pull <name>`. There is no fallback model. From Docker, Ollama on the host is `http://host.docker.internal:11434`. On Linux, Compose sets `host-gateway` for that name. Ollama must listen on an address the container can reach (`OLLAMA_HOST=0.0.0.0` is common; that exposes Ollama on your LAN if the firewall allows it, so prefer a localhost bind plus Docker's host gateway if your Ollama build supports it).

## Embedding model unavailable or out of memory

The first index downloads `sentence-transformers/all-MiniLM-L6-v2`. A missing cache is reported by the health check and is not itself a crash. A dimension other than 384 fails the document with an error that names both widths.

MiniLM is small. The failure mode for a larger model you configure yourself is usually the worker being killed. Keep worker concurrency at 1. The Compose worker sets `shm_size: 1gb` because PyTorch sometimes fails in the default 64 MB shared memory.

## PDF extraction failures

Encrypted PDFs are rejected. Files without a `%PDF-` header are rejected before storage. Scanned pages with no text fail indexing and say that OCR is required. Set `OCR_ENABLED=true` only after installing `requirements-ocr.txt` and the Tesseract binary. Nothing is sent to an online OCR service.

## Port conflicts

Defaults: frontend dev `5173`, Docker frontend `8080`, API `8000`, Postgres `5432`, Redis `6379`, Ollama `11434`. All published Compose ports are on `127.0.0.1`.

## Docker networking

If the worker cannot reach Ollama, open the settings page and confirm the URL is `http://host.docker.internal:11434`, then confirm Ollama answers on the host at `http://127.0.0.1:11434/api/tags`.

If uploads fail with a storage permission error, the bind mount `./storage` is not writable by the container user. The image runs as root for Docker Desktop bind-mount compatibility. That is a local-container tradeoff, not a public exposure, and it is not a substitute for disk permissions on the host.

## CSRF 403

Reload the app so `GET /api/health/` can set the cookie. Calls from another origin are rejected. The Vite dev server must proxy `/api` rather than calling a different host from the page, unless that origin is listed in `CSRF_TRUSTED_ORIGINS` and `CORS_ALLOWED_ORIGINS`.

## Migrations and the vector column

Do not change `EMBEDDING_DIMENSION` and expect old vectors to match. Add a migration that alters the column, then reindex every document from Settings.
