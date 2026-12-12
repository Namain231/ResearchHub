import os
from pathlib import Path

import pytest
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
os.environ.setdefault("DJANGO_DEBUG", "true")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-secret")


def _database_url() -> str:
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql://researchhub:researchhub@127.0.0.1:5432/researchhub",
    )
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    return url


def postgres_reachable() -> bool:
    try:
        import psycopg
    except ImportError:
        return False
    try:
        with psycopg.connect(_database_url(), connect_timeout=3) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        return True
    except Exception:
        return False


def pytest_collection_modifyitems(config, items):
    if postgres_reachable():
        return
    skip = pytest.mark.skip(reason="PostgreSQL is not reachable, so the integration test was not executed.")
    for item in items:
        if "postgres" in item.keywords:
            item.add_marker(skip)
