# Privacy and local operation

ResearchHub is a single-user application for a trusted machine. It has no accounts. Another local process or another user on the same computer can call the API if they can obtain the CSRF cookie. Do not publish the ports.

## What stays on the machine

| Data | Where |
| --- | --- |
| Original PDFs | `storage/uploads/<uuid>.pdf` (Docker bind-mounts this directory) |
| Document rows, chats, settings | PostgreSQL database `researchhub` |
| Chunk text and embeddings | `documents_documentchunk.embedding` (`vector(384)`) |
| Model weights | Hugging Face / sentence-transformers cache, and the Ollama model store |
| Settings row | `common_appsettings` |
| Broker queue | Redis. Task results are not stored |

The API does not return filesystem paths or content hashes.

## What was implemented

- No OpenAI, Anthropic, or other cloud LLM client.
- No cloud embedding client. Embeddings are sentence-transformers.
- No analytics or telemetry package in the frontend.
- Hugging Face telemetry is disabled with `HF_HUB_DISABLE_TELEMETRY=1`.
- Frontend fonts and PDF.js are bundled. Swagger UI is the Spectacular sidecar.
- CORS allows only the local frontend origins in `.env.example`.
- CSRF is enforced for anonymous API writes because DRF otherwise exempts them.
- Uploads must look like PDFs. Stored names are UUIDs. Deletes refuse paths outside the storage root.
- Default published ports are `127.0.0.1` only.

## What is not true

- Docker does not block outbound internet. The first embedding-model load downloads weights from Hugging Face unless they are already cached and `HF_HUB_OFFLINE=1` / `TRANSFORMERS_OFFLINE=1` are set.
- `ollama pull` downloads a model from Ollama's registry.
- `pip` and `npm` download packages during installation.
- If `OLLAMA_BASE_URL` points at a non-local host, prompts are sent there. The settings screen warns when the host is not localhost, `127.0.0.1`, or `host.docker.internal`.
- Encryption at rest is not implemented. Use full-disk encryption if you need it.
- Deleting a document does not erase backups you already copied.

## Offline after setup

After PostgreSQL, Redis, the Python and npm packages, the embedding weights, and an Ollama model are present:

1. Set `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.
2. Do not change the embedding model name.
3. Start Postgres, Redis, the backend, the worker, the frontend, and Ollama.
4. Disconnect the network. Uploads, search, and generation should keep working against cached weights and the local daemon.

This repository's automated tests do not disconnect the network for you. Confirm it on your machine.

## Stricter Docker networking

`docker compose -f docker-compose.yml -f docker-compose.isolated.yml up --build` stops publishing Postgres and Redis on the host. The app still listens on `127.0.0.1:8080` and `127.0.0.1:8000`. Containers can still open outbound connections. Blocking that is a host firewall rule and will also block the first model download and, if written carelessly, the path from the container to Ollama.

## Verify the bind address

Windows:

```powershell
netstat -ano | findstr :8000
netstat -ano | findstr :8080
```

You want `127.0.0.1`, not `0.0.0.0`. Local development must use `python manage.py runserver 127.0.0.1:8000`.

## Delete and backup

Deleting a document in the UI removes the database row, chunks, embeddings, and the PDF when the path is inside the storage directory. `python manage.py purge_orphan_files` deletes PDFs in storage that no row references.

From the repository root, after Compose is up:

```powershell
$dest = Join-Path "backups" (Get-Date -Format "yyyyMMdd-HHmmss")
New-Item -ItemType Directory -Force -Path $dest | Out-Null
docker compose exec -T postgres pg_dump -U researchhub -Fc researchhub -f /tmp/researchhub.dump
docker compose cp postgres:/tmp/researchhub.dump "$dest/researchhub.dump"
Copy-Item -Recurse "storage\uploads" "$dest\uploads"
```

Restore the dump with `pg_restore` into an empty database and copy `uploads` back. Treat the backup as private. It contains your papers and the text extracted from them.

Redis has a local password (`researchhub-local` unless you change it) and is bound to localhost when published. It is still available to other local programs. Do not forward port 6379.
