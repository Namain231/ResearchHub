import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { fetchDocumentStats, fetchDocuments } from "../services/documents";
import { fetchConversations } from "../services/conversations";
import { fetchDependencies } from "../services/settings";
import { errorMessage } from "../services/api";
import { Alert, EmptyState } from "../components/common/Alert";
import { StatusBadge } from "../components/common/StatusBadge";
import { formatWhen } from "../utils/format";

export function DashboardPage() {
  const stats = useQuery({ queryKey: ["document-stats"], queryFn: fetchDocumentStats });
  const documents = useQuery({
    queryKey: ["documents", "recent"],
    queryFn: () => fetchDocuments({ pageSize: 5 }),
  });
  const conversations = useQuery({ queryKey: ["conversations"], queryFn: fetchConversations });
  const dependencies = useQuery({ queryKey: ["dependencies"], queryFn: fetchDependencies, retry: false });

  const error = stats.error || documents.error || conversations.error;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-serif text-3xl">Dashboard</h1>
          <p className="mt-1 text-sm text-muted">Your library and recent research conversations.</p>
        </div>
        <div className="flex gap-2">
          <Link className="btn-primary" to="/documents">
            Upload papers
          </Link>
          <Link className="btn-ghost" to="/chat">
            Start a conversation
          </Link>
        </div>
      </div>
      {error ? <Alert>{errorMessage(error)}</Alert> : null}
      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Documents" value={stats.data?.total} />
        <Stat label="Indexed" value={stats.data?.completed} />
        <Stat label="Processing" value={stats.data?.processing} />
        <Stat label="Failed" value={stats.data?.failed} />
      </section>
      {dependencies.data ? (
        <section className="card p-4">
          <h2 className="font-serif text-lg">Local services</h2>
          <ul className="mt-3 grid gap-2 sm:grid-cols-2">
            {Object.entries(dependencies.data.checks).map(([name, check]) => (
              <li key={name} className="text-sm">
                <span className={check.ok ? "text-ok" : "text-warn"}>{check.ok ? "Ready" : "Needs attention"}</span>
                <span className="text-muted"> · {name.replaceAll("_", " ")} — {check.detail}</span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      <div className="grid gap-4 lg:grid-cols-2">
        <section>
          <h2 className="mb-2 font-serif text-lg">Recent uploads</h2>
          {documents.data && documents.data.results.length === 0 ? (
            <EmptyState title="No papers yet" body="Upload a PDF to extract text, embed it locally, and make it searchable." />
          ) : (
            <ul className="space-y-2">
              {(documents.data?.results || []).map((document) => (
                <li key={document.id} className="card flex items-center justify-between gap-3 px-4 py-3">
                  <div>
                    <p className="font-medium">{document.title}</p>
                    <p className="text-xs text-muted">{formatWhen(document.created_at)}</p>
                  </div>
                  <StatusBadge status={document.status} />
                </li>
              ))}
            </ul>
          )}
        </section>
        <section>
          <h2 className="mb-2 font-serif text-lg">Recent conversations</h2>
          {conversations.data && conversations.data.results.length === 0 ? (
            <EmptyState title="No conversations" body="Ask a question once a paper is indexed." action={<Link className="btn-primary" to="/chat">Open chat</Link>} />
          ) : (
            <ul className="space-y-2">
              {(conversations.data?.results || []).slice(0, 5).map((conversation) => (
                <li key={conversation.id}>
                  <Link className="card block px-4 py-3 hover:border-accent" to={`/chat/${conversation.id}`}>
                    <p className="font-medium">{conversation.title}</p>
                    <p className="text-xs text-muted">{formatWhen(conversation.updated_at)}</p>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number | undefined }) {
  return (
    <div className="card px-4 py-3">
      <p className="text-xs uppercase tracking-wide text-muted">{label}</p>
      <p className="mt-1 font-serif text-3xl">{value ?? "—"}</p>
    </div>
  );
}
