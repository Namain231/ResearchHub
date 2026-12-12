import type { Citation } from "../../types/api";

export function CitationList({
  citations,
  onOpen,
}: {
  citations: Citation[];
  onOpen: (citation: Citation) => void;
}) {
  if (!citations.length) {
    return null;
  }
  return (
    <section className="mt-3" aria-label="Sources">
      <p className="text-xs uppercase tracking-wide text-muted">Sources from retrieved passages</p>
      <ol className="mt-2 space-y-2">
        {citations.map((citation) => (
          <li key={citation.chunk_id} className="rounded-md border border-line bg-canvas px-3 py-2">
            <button type="button" className="text-left text-sm font-medium text-accent hover:underline" onClick={() => onOpen(citation)}>
              {citation.document_title} · p. {citation.page_number}
            </button>
            <p className="mt-1 text-sm text-muted">{citation.excerpt}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
