import json
import logging

from django.http import StreamingHttpResponse
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.conversations.models import Conversation
from apps.conversations.serializers import ChatRequestSerializer, MessageSerializer
from services.errors import LLMError, ResearchHubError
from services.rag.chat import ChatService, elapsed_ms

logger = logging.getLogger(__name__)


def _payload(turn, assistant) -> dict:
    timings = {}
    if assistant.metadata:
        timings = assistant.metadata.get("timings") or {}
    return {
        "conversation_id": str(turn.conversation.id),
        "user_message": MessageSerializer(turn.user_message).data,
        "message": MessageSerializer(assistant).data,
        "timings": timings,
    }


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


class ChatView(APIView):
    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service = ChatService()
        try:
            turn = service.start(**serializer.validated_data)
        except Conversation.DoesNotExist as exc:
            raise NotFound("Conversation not found.") from exc
        if turn.assistant is None:
            import time

            started = time.perf_counter()
            text = service.pipeline.generate(turn.preparation, config=turn.config)
            assistant = service.finish(turn, text, elapsed_ms(started))
        else:
            assistant = turn.assistant
        return Response(_payload(turn, assistant))


class ChatStreamView(APIView):
    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service = ChatService()
        try:
            turn = service.start(**serializer.validated_data)
        except Conversation.DoesNotExist as exc:
            raise NotFound("Conversation not found.") from exc

        if turn.assistant is not None:
            body = _payload(turn, turn.assistant)

            def replay():
                yield _sse("token", {"text": turn.assistant.content})
                yield _sse("done", body)

            return _stream(replay())

        def generate():
            import time

            started = time.perf_counter()
            parts: list[str] = []
            try:
                for token in service.pipeline.llm.stream(
                    turn.preparation.messages,
                    temperature=turn.config.temperature,
                    max_tokens=turn.config.max_tokens,
                ):
                    parts.append(token)
                    yield _sse("token", {"text": token})
                text = "".join(parts).strip()
                if not text:
                    raise LLMError("The model returned an empty answer.")
                assistant = service.finish(turn, text, elapsed_ms(started))
                yield _sse("done", _payload(turn, assistant))
            except GeneratorExit:
                raise
            except Exception as exc:
                logger.exception("Chat stream failed for conversation %s", turn.conversation.id)
                detail = str(exc) if isinstance(exc, ResearchHubError) else "Answer generation failed."
                yield _sse("error", {"detail": detail})

        return _stream(generate())


def _stream(iterator):
    response = StreamingHttpResponse(iterator, content_type="text/event-stream; charset=utf-8")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response
