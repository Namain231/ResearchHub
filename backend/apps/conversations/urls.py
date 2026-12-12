from django.urls import path

from apps.conversations.views import ConversationDetailView, ConversationListCreateView

urlpatterns = [
    path("", ConversationListCreateView.as_view(), name="conversation-list"),
    path("<uuid:pk>/", ConversationDetailView.as_view(), name="conversation-detail"),
]
