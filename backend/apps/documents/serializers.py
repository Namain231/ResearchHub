from rest_framework import serializers

from apps.documents.models import Document


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = [
            "id",
            "title",
            "original_filename",
            "file_size",
            "page_count",
            "mime_type",
            "status",
            "error_message",
            "chunk_count",
            "embedding_model",
            "indexed_chunk_size",
            "indexed_chunk_overlap",
            "created_at",
            "updated_at",
            "processed_at",
            "processing_stats",
        ]
        read_only_fields = fields


class DocumentStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ["id", "status", "error_message", "chunk_count", "page_count", "updated_at"]
        read_only_fields = fields
