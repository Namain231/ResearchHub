def test_document_serializer_does_not_expose_storage_paths():
    from apps.documents.serializers import DocumentSerializer

    fields = set(DocumentSerializer.Meta.fields)
    assert "file_path" not in fields
    assert "content_hash" not in fields
    assert "stored_filename" not in fields
