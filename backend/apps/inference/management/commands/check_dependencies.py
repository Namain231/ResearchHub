import json
import sys

from django.core.management.base import BaseCommand

from apps.common.health import dependency_report


class Command(BaseCommand):
    help = "Check PostgreSQL, Redis, Ollama, and the local embedding-model cache."

    def handle(self, *args, **options):
        report = dependency_report()
        self.stdout.write(json.dumps(report, indent=2))
        if report["status"] != "ok":
            sys.exit(1)
