from django.conf import settings
from django.db import models


class AppSettings(models.Model):
    """Single local configuration row. Infrastructure URLs stay in the environment."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    llm_model = models.CharField(max_length=255, default=settings.DEFAULT_LLM_MODEL)
    embedding_model = models.CharField(max_length=255, default=settings.DEFAULT_EMBEDDING_MODEL)
    chunk_size = models.PositiveIntegerField(default=1000)
    chunk_overlap = models.PositiveIntegerField(default=150)
    retrieval_top_k = models.PositiveSmallIntegerField(default=5)
    similarity_threshold = models.FloatField(default=0.30)
    max_tokens = models.PositiveIntegerField(default=1024)
    temperature = models.FloatField(default=0.2)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Application settings"

    def save(self, *args, **kwargs) -> None:
        self.id = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls) -> "AppSettings":
        row, _created = cls.objects.get_or_create(pk=1)
        return row
