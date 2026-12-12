from __future__ import annotations

import logging

from django.conf import settings

logger = logging.getLogger(__name__)


def check_database() -> dict:
    from django.db import connection

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
            row = cursor.fetchone()
    except Exception as exc:
        logger.info("Database health check failed: %s", exc.__class__.__name__)
        return {"ok": False, "detail": f"PostgreSQL is not reachable ({exc.__class__.__name__})."}
    if not row:
        return {"ok": False, "detail": "PostgreSQL is up, but the pgvector extension is not installed."}
    return {"ok": True, "detail": f"pgvector {row[0]}"}


def check_redis() -> dict:
    try:
        import redis

        client = redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
        client.ping()
    except Exception as exc:
        logger.info("Redis health check failed: %s", exc.__class__.__name__)
        return {"ok": False, "detail": f"Redis is not reachable ({exc.__class__.__name__})."}
    return {"ok": True, "detail": "reachable"}


def check_ollama() -> dict:
    from apps.common.models import AppSettings
    from services.errors import LLMError
    from services.llm.ollama import OllamaClient, model_is_installed

    try:
        configured = AppSettings.load().llm_model
    except Exception as exc:
        return {"ok": False, "detail": f"Settings could not be read ({exc.__class__.__name__})."}
    client = OllamaClient(settings.OLLAMA_BASE_URL, configured)
    try:
        models = client.list_models()
    except LLMError as exc:
        return {"ok": False, "detail": str(exc)}
    if not model_is_installed(configured, models):
        return {
            "ok": False,
            "detail": (
                f"Ollama is running, but '{configured}' is not installed. "
                f"Run: ollama pull {configured}"
            ),
        }
    return {"ok": True, "detail": "reachable"}


def check_embedding_model() -> dict:
    from services.runtime import get_runtime_config
    from services.vector_store.store import embedding_cache_present

    try:
        config = get_runtime_config()
    except Exception as exc:
        return {"ok": False, "detail": f"Settings could not be read ({exc.__class__.__name__})."}
    if embedding_cache_present(config.embedding_model):
        return {
            "ok": True,
            "detail": (
                f"Cached locally. Expected dimension {config.embedding_dimension}. "
                "The real model dimension is checked when the model loads."
            ),
        }
    return {
        "ok": False,
        "detail": (
            f"'{config.embedding_model}' was not found in the local Hugging Face cache. "
            "The first indexing run downloads it. After that, set HF_HUB_OFFLINE=1."
        ),
    }


def dependency_report() -> dict:
    checks = {
        "database": check_database(),
        "redis": check_redis(),
        "ollama": check_ollama(),
        "embedding_model": check_embedding_model(),
    }
    healthy = all(item["ok"] for item in checks.values())
    return {"status": "ok" if healthy else "degraded", "checks": checks}


def model_catalog() -> dict:
    from apps.common.models import AppSettings
    from services.errors import LLMError
    from services.llm.ollama import OllamaClient, model_is_installed, ollama_host_is_local
    from services.vector_store.store import embedding_cache_present

    row = AppSettings.load()
    client = OllamaClient(settings.OLLAMA_BASE_URL, row.llm_model)
    error = ""
    models: list[str] = []
    try:
        models = client.list_models()
        reachable = True
    except LLMError as exc:
        reachable = False
        error = str(exc)
    return {
        "ollama_reachable": reachable,
        "ollama_error": error,
        "ollama_models": models,
        "configured_llm": row.llm_model,
        "configured_llm_installed": model_is_installed(row.llm_model, models) if reachable else False,
        "embedding_model": row.embedding_model,
        "embedding_dimension_expected": settings.EMBEDDING_DIMENSION,
        "embedding_cached": embedding_cache_present(row.embedding_model),
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "ollama_is_local": ollama_host_is_local(settings.OLLAMA_BASE_URL),
    }
