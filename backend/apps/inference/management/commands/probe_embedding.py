from django.core.management.base import BaseCommand

from services.embeddings.service import SentenceTransformerEmbedder
from services.runtime import get_runtime_config


class Command(BaseCommand):
    help = "Load the configured embedding model locally and print its vector dimension."

    def handle(self, *args, **options):
        config = get_runtime_config()
        embedder = SentenceTransformerEmbedder(config.embedding_model, config.embedding_dimension)
        vector = embedder.embed_query("dimension probe")
        self.stdout.write(
            f"model={config.embedding_model} dimension={len(vector)} expected={config.embedding_dimension}"
        )
