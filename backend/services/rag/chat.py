from __future__ import annotations

import time
from dataclasses import dataclass

from apps.conversations.models import Conversation, Message
from apps.documents.models import Document, DocumentStatus
from services.errors import RetrievalError
from services.rag.pipeline import Preparation, RAGPipeline
from services.runtime import get_runtime_config
from services.types import RuntimeConfig
from services.wiring import build_rag_pipeline


@dataclass
class Turn:
    conversation: Conversation
    user_message: Message
    preparation: Preparation
    config: RuntimeConfig
    assistant: Message | None = None


class ChatService:
    def __init__(self, pipeline: RAGPipeline | None = None) -> None:
        self.pipeline = pipeline

    def start(self, *, question: str, conversation_id=None, document_ids: list | None = None) -> Turn:
        question = _validate_question(question)
        conversation = _load_conversation(conversation_id)
        history = _history(conversation) if conversation is not None else []
        scope = resolve_scope(document_ids)
        config = get_runtime_config()
        if self.pipeline is None:
            self.pipeline = build_rag_pipeline(config)
        preparation = self.pipeline.prepare(
            question,
            document_ids=scope,
            history=history,
            config=config,
        )
        if conversation is None:
            conversation = Conversation.objects.create(title=_title_from_question(question))
        elif conversation.title.strip() in {"", "New conversation"}:
            conversation.title = _title_from_question(question)
        user_message = Message.objects.create(
            conversation=conversation,
            role=Message.Role.USER,
            content=question,
            citations=[],
        )
        assistant = None
        if preparation.insufficient:
            timings = dict(preparation.timings)
            timings["generate_ms"] = 0
            timings["total_ms"] = timings.get("embed_ms", 0) + timings.get("retrieve_ms", 0)
            assistant = _save_assistant(conversation, preparation.answer or "", [], timings)
        conversation.save(update_fields=["title", "updated_at"])
        return Turn(
            conversation=conversation,
            user_message=user_message,
            preparation=preparation,
            config=config,
            assistant=assistant,
        )

    def finish(self, turn: Turn, content: str, generate_ms: int) -> Message:
        timings = dict(turn.preparation.timings)
        timings["generate_ms"] = generate_ms
        timings["total_ms"] = timings.get("embed_ms", 0) + timings.get("retrieve_ms", 0) + generate_ms
        message = _save_assistant(turn.conversation, content, turn.preparation.citations, timings)
        turn.conversation.save(update_fields=["updated_at"])
        turn.assistant = message
        return message


def resolve_scope(document_ids: list | None) -> list[str] | None:
    if not document_ids:
        if not Document.objects.filter(status=DocumentStatus.COMPLETED).exists():
            raise RetrievalError(
                "No indexed documents are available. Upload a PDF and wait until indexing completes."
            )
        return None
    requested = [str(value) for value in document_ids]
    found = list(Document.objects.filter(id__in=requested))
    found_ids = {str(document.id) for document in found}
    if any(value not in found_ids for value in requested):
        raise RetrievalError("One of the selected documents does not exist.")
    not_ready = [document for document in found if document.status != DocumentStatus.COMPLETED]
    if not_ready:
        label = not_ready[0].get_status_display()
        raise RetrievalError(f"'{not_ready[0].title}' is not indexed yet (status: {label}).")
    return requested


def elapsed_ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)


def _validate_question(question: str) -> str:
    text = (question or "").strip()
    if not text:
        raise RetrievalError("Enter a question.")
    if len(text) > 4000:
        raise RetrievalError("Question is too long. Maximum 4000 characters.")
    return text


def _load_conversation(conversation_id) -> Conversation | None:
    if not conversation_id:
        return None
    return Conversation.objects.get(pk=conversation_id)


def _history(conversation: Conversation) -> list[tuple[str, str]]:
    rows = list(conversation.messages.order_by("-created_at", "-id")[:6])
    rows.reverse()
    return [(row.role, row.content) for row in rows]


def _title_from_question(question: str) -> str:
    collapsed = " ".join(question.split())
    return (collapsed[:80] or "New conversation")


def _save_assistant(conversation: Conversation, content: str, citations: list[dict], timings: dict) -> Message:
    return Message.objects.create(
        conversation=conversation,
        role=Message.Role.ASSISTANT,
        content=content,
        citations=citations,
        metadata={"timings": timings},
    )
