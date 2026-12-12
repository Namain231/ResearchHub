import type { ResearchDocument } from "../../types/api";
import { formatBytes, formatWhen, isProcessing } from "../../utils/format";
import { StatusBadge } from "../common/StatusBadge";
import { Spinner } from "../common/Alert";

export function DocumentTable({
  documents,
  onPreview,
  onDelete,
  onRetry,
}: {
  documents: ResearchDocument[];
  onPreview: (document: ResearchDocument, page?: number) => void;
  onDelete: (document: ResearchDocument) => void;
  onRetry: (document: ResearchDocument) => void;
}) {
  return (
    <ul className="space-y-2">
      {documents.map((document) => (
        <li key={document.id} className="card grid gap-3 p-4 md:grid-cols-[1fr_auto] md:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="font-medium">{document.title}</h3>
              <StatusBadge status={document.status} />
              {isProcessing(document.status) ? <Spinner /> : null}
            </div>
            <p className="mt-1 text-sm text-muted">{document.original_filename}</p>
            <p className="mt-1 text-xs text-muted">
              {formatBytes(document.file_size)} · {document.page_count ?? "—"} pages · {document.chunk_count} chunks · updated {formatWhen(document.updated_at)}
            </p>
            {document.error_message ? <p className="mt-2 text-sm text-danger">{document.error_message}</p> : null}
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" className="btn-ghost" onClick={() => onPreview(document, 1)}>
              Preview
            </button>
            {(document.status === "failed" || (isProcessing(document.status) && document.status !== "pending")) ? (
              <button type="button" className="btn-ghost" onClick={() => onRetry(document)}>
                Retry
              </button>
            ) : null}
            {document.status === "completed" ? (
              <button type="button" className="btn-ghost" onClick={() => onRetry(document)}>
                Reindex
              </button>
            ) : null}
            <button type="button" className="btn-danger" onClick={() => onDelete(document)}>
              Delete
            </button>
          </div>
        </li>
      ))}
    </ul>
  );
}
