import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { deleteConversation, fetchConversations, renameConversation } from "../services/conversations";
import { errorMessage } from "../services/api";
import { Alert, EmptyState } from "../components/common/Alert";
import { Modal } from "../components/common/Modal";
import { formatWhen } from "../utils/format";
import type { Conversation } from "../types/api";

export function HistoryPage() {
  const queryClient = useQueryClient();
  const conversations = useQuery({ queryKey: ["conversations"], queryFn: fetchConversations });
  const [pending, setPending] = useState<Conversation | null>(null);
  const [error, setError] = useState("");

  const remove = useMutation({
    mutationFn: (id: string) => deleteConversation(id),
    onSuccess: async () => {
      setPending(null);
      await queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
    onError: (err: unknown) => setError(errorMessage(err)),
  });

  const rename = useMutation({
    mutationFn: ({ id, title }: { id: string; title: string }) => renameConversation(id, title),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
    onError: (err: unknown) => setError(errorMessage(err)),
  });

  return (
    <div className="space-y-4">
      <div className="flex items-end justify-between gap-3">
        <div>
          <h1 className="font-serif text-3xl">Conversation history</h1>
          <p className="mt-1 text-sm text-muted">Stored in the local database, with the citations that were saved.</p>
        </div>
        <Link className="btn-primary" to="/chat">
          New conversation
        </Link>
      </div>
      {error ? <Alert>{error}</Alert> : null}
      {conversations.isError ? <Alert>{errorMessage(conversations.error)}</Alert> : null}
      {conversations.data && conversations.data.results.length === 0 ? (
        <EmptyState title="No conversations yet" body="A conversation is created when you send the first question." />
      ) : null}
      <ul className="space-y-2">
        {(conversations.data?.results || []).map((conversation) => (
          <li key={conversation.id} className="card flex flex-wrap items-center justify-between gap-3 px-4 py-3">
            <div>
              <Link className="font-medium hover:underline" to={`/chat/${conversation.id}`}>
                {conversation.title}
              </Link>
              <p className="text-xs text-muted">
                {conversation.message_count ?? 0} messages · updated {formatWhen(conversation.updated_at)}
              </p>
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                className="btn-ghost"
                onClick={() => {
                  const title = window.prompt("Rename conversation", conversation.title);
                  if (title && title.trim()) {
                    rename.mutate({ id: conversation.id, title: title.trim() });
                  }
                }}
              >
                Rename
              </button>
              <button type="button" className="btn-danger" onClick={() => setPending(conversation)}>
                Delete
              </button>
            </div>
          </li>
        ))}
      </ul>
      {pending ? (
        <Modal title="Delete conversation" onClose={() => setPending(null)}>
          <p className="text-sm">Delete “{pending.title}” and its messages from this machine?</p>
          <div className="mt-4 flex justify-end gap-2">
            <button type="button" className="btn-ghost" onClick={() => setPending(null)}>
              Cancel
            </button>
            <button type="button" className="btn-danger" onClick={() => remove.mutate(pending.id)}>
              Delete
            </button>
          </div>
        </Modal>
      ) : null}
    </div>
  );
}
