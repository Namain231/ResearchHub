from rest_framework import serializers

from apps.conversations.models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    timings = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ["id", "role", "content", "citations", "timings", "created_at"]
        read_only_fields = fields

    def get_timings(self, obj: Message):
        metadata = obj.metadata or {}
        return metadata.get("timings")


class ConversationListSerializer(serializers.ModelSerializer):
    message_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Conversation
        fields = ["id", "title", "created_at", "updated_at", "message_count"]
        read_only_fields = fields


class ConversationDetailSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(many=True, read_only=True)
    message_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = ["id", "title", "created_at", "updated_at", "message_count", "messages"]
        read_only_fields = fields

    def get_message_count(self, obj: Conversation) -> int:
        return len(obj.messages.all())


class ConversationWriteSerializer(serializers.ModelSerializer):
    title = serializers.CharField(max_length=200, required=False, allow_blank=False)

    class Meta:
        model = Conversation
        fields = ["id", "title", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_title(self, value: str) -> str:
        title = " ".join(value.split())
        if not title:
            raise serializers.ValidationError("Enter a title.")
        return title[:200]


class ChatRequestSerializer(serializers.Serializer):
    conversation_id = serializers.UUIDField(required=False, allow_null=True)
    question = serializers.CharField()
    document_ids = serializers.ListField(child=serializers.UUIDField(), required=False, allow_empty=True)
