from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from apps.documents.models import Document


class Command(BaseCommand):
    help = "Delete PDF files in storage that no document row references."

    def handle(self, *args, **options):
        root = Path(settings.DOCUMENT_STORAGE_ROOT)
        if not root.exists():
            self.stdout.write("Storage directory does not exist.")
            return
        referenced = set(Document.objects.values_list("stored_filename", flat=True))
        removed = 0
        for path in root.glob("*.pdf"):
            if path.name not in referenced:
                path.unlink()
                removed += 1
                self.stdout.write(f"removed {path.name}")
        self.stdout.write(self.style.SUCCESS(f"Removed {removed} orphan file(s)."))
