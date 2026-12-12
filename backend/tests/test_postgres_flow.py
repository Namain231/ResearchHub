from pathlib import Path

import fitz
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.documents.models import Document, DocumentChunk
from apps.documents.services import delete_document
from services.ingestion import run_ingestion
from services.rag.chat import ChatService
from services.rag.pipeline import RAGPipeline
from services.vector_store.store import PgVectorStore
from tests.fakes import FakeLLM, HashingEmbedder


pytestmark = [pytest.mark.postgres, pytest.mark.django_db]


def _pdf(path: Path) -> None:
    document = fitz.open()
    document.new_page().insert_text((72, 72), "Alpha method improves accuracy by 12 percent over the baseline transformer.")
    document.new_page().insert_text((72, 72), "The authors list limited dataset size as the primary limitation.")
    document.save(path)
    document.close()


def test_upload_index_answer_and_delete(tmp_path: Path, settings, django_capture_on_commit_callbacks):
    settings.DOCUMENT_STORAGE_ROOT = tmp_path
    pdf_path = tmp_path / "source.pdf"
    _pdf(pdf_path)
    client = APIClient()
    upload = SimpleUploadedFile("sample.pdf", pdf_path.read_bytes(), content_type="application/pdf")
    bad = SimpleUploadedFile("notes.txt", b"hello", content_type="text/plain")

    rejected = client.post("/api/documents/upload/", {"files": bad})
    assert rejected.status_code == 400

    with django_capture_on_commit_callbacks():
        created = client.post("/api/documents/upload/", {"files": upload})
    assert created.status_code == 201, created.data
    body = created.data["created"][0]
    assert "file_path" not in body
    document_id = body["id"]

    run_ingestion(document_id, 1, embedder=HashingEmbedder())
    document = Document.objects.get(pk=document_id)
    assert document.status == "completed"
    assert document.page_count == 2
    assert DocumentChunk.objects.filter(document=document, page_number=2).exists()

    page_two = DocumentChunk.objects.get(document=document, page_number=2)
    hits = PgVectorStore().search(
        HashingEmbedder().embed_query(page_two.content),
        top_k=5,
        document_ids=[document_id],
        threshold=0.2,
    )
    assert hits
    assert hits[0].page_number == 2
    assert hits[0].document_id == document_id

    llm = FakeLLM()
    service = ChatService(RAGPipeline(HashingEmbedder(), PgVectorStore(), llm))
    turn = service.start(conversation_id=None, question=page_two.content, document_ids=[document_id])
    assert turn.preparation.citations[0]["page_number"] == 2
    answer = service.pipeline.generate(turn.preparation, config=turn.config)
    assistant = service.finish(turn, answer, 4)
    assert "999" in assistant.content
    assert assistant.citations[0]["page_number"] == 2
    assert llm.calls == 1

    listed = client.get(f"/api/conversations/{turn.conversation.id}/")
    assert listed.status_code == 200
    assert len(listed.data["messages"]) == 2

    removal = delete_document(document)
    assert removal["file_removed"] is True
    assert not Document.objects.filter(pk=document_id).exists()
    assert not DocumentChunk.objects.filter(document_id=document_id).exists()
    assert not Path(document.file_path).exists()
