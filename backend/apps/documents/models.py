import uuid

from django.db import models
from pgvector.django import HnswIndex, VectorField


class DocumentStatus(models.TextChoices):
    UPLOADED = "uploaded", "Uploaded"
    PENDING = "pending", "Pending"
    EXTRACTING = "extracting", "Extracting text"
    CHUNKING = "chunking", "Chunking"
    EMBEDDING = "embedding", "Generating embeddings"
    INDEXING = "indexing", "Indexing"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


PROCESSING_STATUSES = [
    DocumentStatus.UPLOADED,
    DocumentStatus.PENDING,
    DocumentStatus.EXTRACTING,
    DocumentStatus.CHUNKING,
    DocumentStatus.EMBEDDING,
    DocumentStatus.INDEXING,
]


class Document(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=500)
    original_filename = models.CharField(max_length=255)
    stored_filename = models.CharField(max_length=255, unique=True)
    file_path = models.CharField(max_length=1024)
    content_hash = models.CharField(max_length=64, unique=True)
    file_size = models.PositiveBigIntegerField()
    page_count = models.PositiveIntegerField(null=True, blank=True)
    mime_type = models.CharField(max_length=127, default="application/pdf")
    status = models.CharField(
        max_length=32,
        choices=DocumentStatus.choices,
        default=DocumentStatus.PENDING,
        db_index=True,
    )
    error_message = models.TextField(blank=True, default="")
    chunk_count = models.PositiveIntegerField(default=0)
    embedding_model = models.CharField(max_length=255, blank=True, default="")
    indexed_chunk_size = models.PositiveIntegerField(null=True, blank=True)
    indexed_chunk_overlap = models.PositiveIntegerField(null=True, blank=True)
    ingest_generation = models.PositiveIntegerField(default=0)
    processing_stats = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["-created_at"], name="document_created_idx"),
        ]

    def __str__(self) -> str:
        return self.title


class DocumentChunk(models.Model):
    """One retrieval unit. The embedding column is 384-wide for all-MiniLM-L6-v2.

    HNSW with cosine ops fits a personal library: it does not need a separate
    training step (unlike IVFFlat) and keeps approximate search stable as
    papers are added. The trade-off is extra memory and a slower first build,
    which is acceptable for thousands to low hundreds of thousands of chunks.
    Queries set hnsw.ef_search for the recall/latency balance.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(Document, related_name="chunks", on_delete=models.CASCADE)
    content = models.TextField()
    page_number = models.PositiveIntegerField()
    chunk_index = models.PositiveIntegerField()
    embedding = VectorField(dimensions=384)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["document", "chunk_index"],
                name="unique_chunk_index_per_document",
            ),
            models.CheckConstraint(condition=models.Q(page_number__gte=1), name="chunk_page_gte_1"),
            models.CheckConstraint(condition=models.Q(chunk_index__gte=0), name="chunk_index_gte_0"),
        ]
        indexes = [
            HnswIndex(
                name="chunk_embedding_hnsw_idx",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            )
        ]

    def __str__(self) -> str:
        return f"{self.document_id}#{self.chunk_index}"
