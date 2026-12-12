from django.db.models import Count
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView

from apps.conversations.models import Conversation
from apps.conversations.serializers import (
    ConversationDetailSerializer,
    ConversationListSerializer,
    ConversationWriteSerializer,
)


class ConversationListCreateView(ListCreateAPIView):
    def get_queryset(self):
        return Conversation.objects.annotate(message_count=Count("messages"))

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ConversationWriteSerializer
        return ConversationListSerializer


class ConversationDetailView(RetrieveUpdateDestroyAPIView):
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return Conversation.objects.prefetch_related("messages")

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return ConversationWriteSerializer
        return ConversationDetailSerializer
