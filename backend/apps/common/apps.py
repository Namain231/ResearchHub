import logging

from django.apps import AppConfig
from django.conf import settings

logger = logging.getLogger(__name__)


class CommonConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.common"
    label = "common"

    def ready(self) -> None:
        root = settings.DOCUMENT_STORAGE_ROOT
        try:
            root.mkdir(parents=True, exist_ok=True)
        except OSError:
            logger.warning("Document storage is not writable.")
        public = (settings.REPO_ROOT / "frontend" / "public").resolve()
        try:
            root.resolve().relative_to(public)
        except ValueError:
            return
        logger.error("Document storage is inside frontend public files. Move DOCUMENT_STORAGE_ROOT.")
