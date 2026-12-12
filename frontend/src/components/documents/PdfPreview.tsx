import { useEffect, useRef, useState } from "react";
import { previewUrl } from "../../services/documents";

export function PdfPreview({ documentId, pageNumber }: { documentId: string; pageNumber: number }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [pageCount, setPageCount] = useState(0);
  const [page, setPage] = useState(pageNumber || 1);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setPage(pageNumber || 1);
  }, [pageNumber, documentId]);

  useEffect(() => {
    let cancelled = false;
    const canvas = canvasRef.current;
    async function render() {
      if (!canvas) {
        return;
      }
      setLoading(true);
      setError("");
      try {
        const pdfjs = await import("pdfjs-dist");
        const worker = await import("pdfjs-dist/build/pdf.worker.min.mjs?url");
        pdfjs.GlobalWorkerOptions.workerSrc = worker.default;
        const response = await fetch(previewUrl(documentId), { credentials: "include" });
        if (!response.ok) {
          throw new Error(`Preview failed (${response.status}).`);
        }
        const data = await response.arrayBuffer();
        const pdf = await pdfjs.getDocument({ data }).promise;
        if (cancelled) {
          return;
        }
        setPageCount(pdf.numPages);
        const target = Math.min(Math.max(page, 1), pdf.numPages);
        const pdfPage = await pdf.getPage(target);
        const containerWidth = canvas.parentElement?.clientWidth || 720;
        const unscaled = pdfPage.getViewport({ scale: 1 });
        const viewport = pdfPage.getViewport({ scale: Math.min(1.6, containerWidth / unscaled.width) });
        canvas.width = viewport.width;
        canvas.height = viewport.height;
        const context = canvas.getContext("2d");
        if (!context) {
          throw new Error("Canvas is not available.");
        }
        await pdfPage.render({ canvasContext: context, viewport }).promise;
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Could not render the PDF.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    void render();
    return () => {
      cancelled = true;
    };
  }, [documentId, page]);

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <button type="button" className="btn-ghost" onClick={() => setPage((current) => Math.max(1, current - 1))} disabled={page <= 1}>
          Previous
        </button>
        <label className="text-sm text-muted">
          Page
          <input
            className="field ml-2 w-20"
            type="number"
            min={1}
            max={pageCount || undefined}
            value={page}
            onChange={(event) => setPage(Number(event.target.value) || 1)}
          />
        </label>
        <span className="text-sm text-muted">{pageCount ? `of ${pageCount}` : ""}</span>
        <button
          type="button"
          className="btn-ghost"
          onClick={() => setPage((current) => (pageCount ? Math.min(pageCount, current + 1) : current + 1))}
          disabled={pageCount > 0 && page >= pageCount}
        >
          Next
        </button>
        <a className="btn-ghost" href={previewUrl(documentId)} target="_blank" rel="noreferrer">
          Open PDF
        </a>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      {loading ? <p className="text-sm text-muted">Rendering page…</p> : null}
      <canvas ref={canvasRef} className="max-w-full border border-line bg-white" />
    </div>
  );
}
