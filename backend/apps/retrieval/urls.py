from django.urls import path

from apps.retrieval.views import ChatStreamView, ChatView

urlpatterns = [
    path("", ChatView.as_view(), name="chat"),
    path("stream/", ChatStreamView.as_view(), name="chat-stream"),
]
