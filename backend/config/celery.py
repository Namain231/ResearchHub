from __future__ import annotations

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("researchhub")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.conf.imports = ("tasks.ingestion",)
app.autodiscover_tasks()
