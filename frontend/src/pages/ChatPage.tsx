import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchConversation, fetchConversations } from "../services/conversations";
import { fetchDocuments } from "../services/documents";
import { streamChat } from "../services/chat";
import { emptyStreamState, reduceStream, type StreamState } from "../utils/sse";
import { useUiStore } from "../stores/ui";
import { Alert } from "../components/common/Alert";
import { Modal } from "../components/common/Modal";
import { CitationList } from "../components/citations/CitationList";
import { PdfPreview } from "../components/documents/PdfPreview";
import { MarkdownMessage } from "../components/chat/MarkdownMessage";
import type { ChatMessage, Citation } from "../types/api";

export function ChatPage() {
  const { conversationId } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const scopeMode = useUiStore((state) => state.scopeMode);
  const setScopeMode = useUiStore((state) => state.setScopeMode);
  const selectedDocumentIds = useUiStore((state) => state.selectedDocumentIds);
  const toggleDocument = useUiStore((state) => state.toggleDocument);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [streaming, setStreaming] = useState<StreamState | null>(null);
  const [preview, setPreview] = useState<{ id: string; title: string; page: number } | null>(null);
  const [sending, setSending] = useState(false);

  const conversations = useQuery({ queryKey: ["conversations"], queryFn: fetchConversations });
  const conversation = useQuery({
    queryKey: ["conversation", conversationId],
    queryFn: () => fetchConversation(conversationId || ""),
    enabled: Boolean(conversationId),
  });
  const indexed = useQuery({
    queryKey: ["documents", "indexed"],
    queryFn: () => fetchDocuments({ status: "completed", pageSize: 100 }),
  });

  const rename = useMutation({
    mutationFn: async (title: string) => {
      const { renameConversation } = await import("../services/conversations");
      return renameConversation(conversationId || "", title);
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["conversations"] });
      await queryClient.invalidateQueries({ queryKey: ["conversation", conversationId] });
    },
  });

  useEffect(() => {
    setStreaming(null);
    setError("");
  }, [conversationId]);

  const messages = conversation.data?.messages || [];
  const indexedDocs = indexed.data?.results || [];
  const selectedTitles = useMemo(
    () => indexedDocs.filter((document) => selectedDocumentIds.includes(document.id)).map((document) => document.title),
    [indexedDocs, selectedDocumentIds],
  );

  async function send() {
    const question = draft.trim();
    if (!question || sending) {
      return;
    }
    if (scopeMode === "selected" && selectedDocumentIds.length === 0) {
      setError("Select at least one indexed document, or switch the scope to all indexed documents.");
      return;
    }
    setError("");
    setDraft("");
    setSending(true);
    let state = emptyStreamState();
    setStreaming(state);
    const controller = new AbortController();
    try {
      await streamChat(
        {
          conversation_id: conversationId || null,
          question,
          document_ids: scopeMode === "selected" ? selectedDocumentIds : [],
        },
        (event) => {
          state = reduceStream(state, event);
          setStreaming({ ...state });
        },
        controller.signal,
      );
      if (state.error) {
        setError(state.error);
      } else if (!state.done) {
        setError("The stream ended before a completed answer was saved.");
      }
      const nextId = state.conversationId || conversationId;
      await queryClient.invalidateQueries({ queryKey: ["conversations"] });
      if (nextId) {
        await queryClient.invalidateQueries({ queryKey: ["conversation", nextId] });
        if (!conversationId) {
          navigate(`/chat/${nextId}`, { replace: true });
        }
      }
      if (state.saved) {
        setStreaming(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "The question could not be sent.");
    } finally {
      setSending(false);
    }
  }

  function openCitation(citation: Citation) {
    setPreview({ id: citation.document_id, title: citation.document_title, page: citation.page_number });
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[220px_1fr]">
      <aside className="card h-fit p-3">
        <Link className="btn-primary w-full" to="/chat">
          New conversation
        </Link>
        <ul className="mt-3 space-y-1">
          {(conversations.data?.results || []).map((item) => (
            <li key={item.id}>
              <Link className={`block rounded-md px-2 py-1.5 text-sm ${item.id === conversationId ? "bg-canvas" : "hover:bg-canvas"}`} to={`/chat/${item.id}`}>
                {item.title}
              </Link>
            </li>
          ))}
        </ul>
      </aside>
      <section className="flex min-h-[70vh] flex-col">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h1 className="font-serif text-3xl">{conversation.data?.title || "Research Chat"}</h1>
          {conversationId ? (
            <button
              type="button"
              className="btn-ghost"
              onClick={() => {
                const title = window.prompt("Rename conversation", conversation.data?.title || "");
                if (title && title.trim()) {
                  rename.mutate(title.trim());
                }
              }}
            >
              Rename
            </button>
          ) : null}
        </div>
        <div className="card mb-3 p-3">
          <div className="flex flex-wrap gap-2" role="group" aria-label="Document scope">
            <button type="button" className={scopeMode === "all" ? "btn-primary" : "btn-ghost"} onClick={() => setScopeMode("all")}>
              All indexed documents
            </button>
            <button type="button" className={scopeMode === "selected" ? "btn-primary" : "btn-ghost"} onClick={() => setScopeMode("selected")}>
              Selected documents
            </button>
          </div>
          {scopeMode === "selected" ? (
            <ul className="mt-3 max-h-40 space-y-1 overflow-auto">
              {indexedDocs.length === 0 ? <li className="text-sm text-muted">No indexed documents yet.</li> : null}
              {indexedDocs.map((document) => (
                <li key={document.id}>
                  <label className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={selectedDocumentIds.includes(document.id)}
                      onChange={() => toggleDocument(document.id)}
                    />
                    {document.title}
                  </label>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-xs text-muted">
              {indexed.data ? `${indexed.data.count} indexed document(s) in scope.` : "Loading indexed documents…"}
              {indexed.data?.next ? " The picker lists the 100 most recent if you switch to a subset." : ""}
            </p>
          )}
          {scopeMode === "selected" && selectedTitles.length > 0 ? (
            <p className="mt-2 text-xs text-muted">Selected: {selectedTitles.join(", ")}</p>
          ) : null}
        </div>
        <div className="flex-1 space-y-4">
          {messages.map((message) => (
            <MessageView key={message.id} message={message} onOpen={openCitation} />
          ))}
          {streaming ? (
            <article className="card p-4" aria-live="polite">
              <p className="text-xs uppercase tracking-wide text-muted">Assistant</p>
              <MarkdownMessage content={streaming.text || "…"} />
              {streaming.saved ? null : streaming.done ? null : <p className="mt-2 text-xs text-muted">Generating locally…</p>}
              {streaming.error ? <p className="mt-2 text-sm text-danger">{streaming.error} This partial text was not saved.</p> : null}
              <CitationList citations={streaming.citations} onOpen={openCitation} />
            </article>
          ) : null}
          {!conversationId && messages.length === 0 && !streaming ? (
            <p className="text-sm text-muted">Ask about the papers you have indexed. Answers cite the retrieved pages.</p>
          ) : null}
        </div>
        {error ? (
          <div className="mt-3">
            <Alert>{error}</Alert>
          </div>
        ) : null}
        <form
          className="mt-4 flex gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            void send();
          }}
        >
          <label className="sr-only" htmlFor="question">
            Question
          </label>
          <textarea
            id="question"
            className="field min-h-12 flex-1"
            placeholder="Ask about your papers"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                void send();
              }
            }}
          />
          <button className="btn-primary self-end" type="submit" disabled={sending || !draft.trim()}>
            {sending ? "Sending" : "Send"}
          </button>
        </form>
      </section>
      {preview ? (
        <Modal title={`${preview.title} · p. ${preview.page}`} onClose={() => setPreview(null)}>
          <PdfPreview documentId={preview.id} pageNumber={preview.page} />
        </Modal>
      ) : null}
    </div>
  );
}

function MessageView({ message, onOpen }: { message: ChatMessage; onOpen: (citation: Citation) => void }) {
  const isUser = message.role === "user";
  return (
    <article className={isUser ? "ml-8" : "card p-4"}>
      <p className="text-xs uppercase tracking-wide text-muted">{isUser ? "You" : "Assistant"}</p>
      {isUser ? <p className="mt-1 whitespace-pre-wrap text-sm">{message.content}</p> : <MarkdownMessage content={message.content} />}
      {!isUser ? <CitationList citations={message.citations || []} onOpen={onOpen} /> : null}
      {!isUser && message.timings?.total_ms != null ? (
        <p className="mt-2 text-xs text-muted">
          Retrieval {message.timings.retrieve_ms ?? 0} ms · generation {message.timings.generate_ms ?? 0} ms
        </p>
      ) : null}
    </article>
  );
}
