from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.documents.models import Document, DocumentStatus
from apps.documents.serializers import DocumentSerializer, DocumentStatusSerializer
from apps.documents.services import (
    delete_document,
    document_stats,
    filter_documents,
    preview_path,
    queue_processing,
    reindex_documents,
    save_uploads,
)

_FILTERABLE = {status.value for status in DocumentStatus} | {"processing"}


class DocumentListView(ListAPIView):
    serializer_class = DocumentSerializer

    def get_queryset(self):
        search = (self.request.query_params.get("search") or "").replace("\x00", "").strip()[:200]
        status = (self.request.query_params.get("status") or "").strip().lower()
        if status and status not in _FILTERABLE:
            raise ValidationError({"status": "Unknown status filter."})
        return filter_documents(search, status)


class DocumentUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        files = request.FILES.getlist("files") or request.FILES.getlist("file")
        result = save_uploads(files)
        payload = {
            "created": DocumentSerializer(result["created"], many=True).data,
            "rejected": result["rejected"],
        }
        if not result["created"]:
            payload["detail"] = "No documents were uploaded."
            return Response(payload, status=400)
        return Response(payload, status=201)


class DocumentStatsView(APIView):
    def get(self, request):
        return Response(document_stats())


class DocumentReindexView(APIView):
    def post(self, request):
        return Response(reindex_documents())


class DocumentDetailView(APIView):
    def get(self, request, document_id):
        document = get_object_or_404(Document, pk=document_id)
        return Response(DocumentSerializer(document).data)

    def delete(self, request, document_id):
        document = get_object_or_404(Document, pk=document_id)
        result = delete_document(document)
        status = 200 if not result["detail"] else 500
        return Response(result, status=status)


class DocumentStatusView(APIView):
    def get(self, request, document_id):
        document = get_object_or_404(Document, pk=document_id)
        return Response(DocumentStatusSerializer(document).data)


class DocumentPreviewView(APIView):
    def get(self, request, document_id):
        document = get_object_or_404(Document, pk=document_id)
        path = preview_path(document)
        if not path.is_file():
            return Response({"detail": "The PDF file is missing from local storage."}, status=404)
        handle = path.open("rb")
        response = FileResponse(
            handle,
            content_type="application/pdf",
            as_attachment=False,
            filename=document.original_filename,
        )
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "private, no-store"
        return response


class DocumentRetryView(APIView):
    def post(self, request, document_id):
        document = get_object_or_404(Document, pk=document_id)
        if document.status == DocumentStatus.PENDING:
            return Response({"detail": "This document is already queued."}, status=409)
        document = queue_processing(document)
        return Response(DocumentSerializer(document).data)
