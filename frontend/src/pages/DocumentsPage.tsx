import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { deleteDocument, fetchDocuments, retryDocument, uploadDocuments } from "../services/documents";
import { errorMessage } from "../services/api";
import { Alert, EmptyState } from "../components/common/Alert";
import { Modal } from "../components/common/Modal";
import { DocumentTable } from "../components/documents/DocumentTable";
import { UploadDropzone } from "../components/documents/UploadDropzone";
import { PdfPreview } from "../components/documents/PdfPreview";
import type { ResearchDocument } from "../types/api";
import { isProcessing } from "../utils/format";

export function DocumentsPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [notice, setNotice] = useState("");
  const [preview, setPreview] = useState<{ id: string; title: string; page: number } | null>(null);
  const [pendingDelete, setPendingDelete] = useState<ResearchDocument | null>(null);

  const documents = useQuery({
    queryKey: ["documents", search, status],
    queryFn: () => fetchDocuments({ search, status, pageSize: 50 }),
    refetchInterval: (query) =>
      query.state.data?.results.some((document) => isProcessing(document.status)) ? 2000 : false,
  });

  const upload = useMutation({
    mutationFn: uploadDocuments,
    onSuccess: async (result) => {
      const rejected = result.rejected.map((item) => `${item.filename}: ${item.detail}`).join(" ");
      setNotice(
        result.created.length
          ? `Uploaded ${result.created.length} file(s). Indexing continues in the background.${rejected ? ` ${rejected}` : ""}`
          : rejected || result.detail || "Upload failed.",
      );
      await queryClient.invalidateQueries({ queryKey: ["documents"] });
      await queryClient.invalidateQueries({ queryKey: ["document-stats"] });
    },
    onError: (error: unknown) => setNotice(errorMessage(error)),
  });

  const remove = useMutation({
    mutationFn: (document: ResearchDocument) => deleteDocument(document.id),
    onSuccess: async () => {
      setPendingDelete(null);
      await queryClient.invalidateQueries({ queryKey: ["documents"] });
      await queryClient.invalidateQueries({ queryKey: ["document-stats"] });
    },
    onError: (error: unknown) => setNotice(errorMessage(error)),
  });

  const retry = useMutation({
    mutationFn: (document: ResearchDocument) => retryDocument(document.id),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["documents"] });
    },
    onError: (error: unknown) => setNotice(errorMessage(error)),
  });

  const filters = useMemo(
    () => [
      ["", "All"],
      ["completed", "Indexed"],
      ["processing", "Processing"],
      ["failed", "Failed"],
    ],
    [],
  );

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-serif text-3xl">Documents</h1>
        <p className="mt-1 text-sm text-muted">PDFs are stored on this machine and indexed by the local worker.</p>
      </div>
      <UploadDropzone disabled={upload.isPending} error={upload.isError ? errorMessage(upload.error) : ""} onFiles={(files) => upload.mutate(files)} />
      {notice ? <Alert tone={notice.startsWith("Uploaded") ? "ok" : "warn"}>{notice}</Alert> : null}
      <div className="flex flex-col gap-3 md:flex-row md:items-center">
        <label className="flex-1 text-sm">
          <span className="sr-only">Search documents</span>
          <input className="field" placeholder="Search by title or filename" value={search} onChange={(event) => setSearch(event.target.value)} />
        </label>
        <div className="flex flex-wrap gap-2" role="group" aria-label="Filter by status">
          {filters.map(([value, label]) => (
            <button key={label} type="button" className={status === value ? "btn-primary" : "btn-ghost"} onClick={() => setStatus(value)}>
              {label}
            </button>
          ))}
        </div>
      </div>
      {documents.isError ? <Alert>{errorMessage(documents.error)}</Alert> : null}
      {documents.isLoading ? <p className="text-sm text-muted">Loading documents…</p> : null}
      {documents.data && documents.data.results.length === 0 ? (
        <EmptyState title="Nothing matches" body="Upload a PDF or change the search and status filter." />
      ) : null}
      {documents.data && documents.data.results.length > 0 ? (
        <DocumentTable
          documents={documents.data.results}
          onPreview={(document, page) => setPreview({ id: document.id, title: document.title, page: page || 1 })}
          onDelete={setPendingDelete}
          onRetry={(document) => retry.mutate(document)}
        />
      ) : null}
      {preview ? (
        <Modal title={preview.title} onClose={() => setPreview(null)}>
          <PdfPreview documentId={preview.id} pageNumber={preview.page} />
        </Modal>
      ) : null}
      {pendingDelete ? (
        <Modal title="Delete document" onClose={() => setPendingDelete(null)}>
          <p className="text-sm">
            This removes the PDF, extracted text, chunks, and embeddings for “{pendingDelete.title}” from this machine.
            Copies in backups you made separately are not removed.
          </p>
          <div className="mt-4 flex justify-end gap-2">
            <button type="button" className="btn-ghost" onClick={() => setPendingDelete(null)}>
              Cancel
            </button>
            <button type="button" className="btn-danger" onClick={() => remove.mutate(pendingDelete)} disabled={remove.isPending}>
              Delete
            </button>
          </div>
        </Modal>
      ) : null}
    </div>
  );
}
