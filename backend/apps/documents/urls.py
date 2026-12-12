from django.urls import path

from apps.documents.views import (
    DocumentDetailView,
    DocumentListView,
    DocumentPreviewView,
    DocumentReindexView,
    DocumentRetryView,
    DocumentStatsView,
    DocumentStatusView,
    DocumentUploadView,
)

urlpatterns = [
    path("", DocumentListView.as_view(), name="document-list"),
    path("upload/", DocumentUploadView.as_view(), name="document-upload"),
    path("stats/", DocumentStatsView.as_view(), name="document-stats"),
    path("reindex/", DocumentReindexView.as_view(), name="document-reindex"),
    path("<uuid:document_id>/", DocumentDetailView.as_view(), name="document-detail"),
    path("<uuid:document_id>/status/", DocumentStatusView.as_view(), name="document-status"),
    path("<uuid:document_id>/preview/", DocumentPreviewView.as_view(), name="document-preview"),
    path("<uuid:document_id>/retry/", DocumentRetryView.as_view(), name="document-retry"),
]
