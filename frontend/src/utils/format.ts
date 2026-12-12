export function formatBytes(size: number): string {
  if (!Number.isFinite(size) || size < 0) {
    return "—";
  }
  if (size < 1024) {
    return `${size} B`;
  }
  if (size < 1024 * 1024) {
    return `${(size / 1024).toFixed(1)} KB`;
  }
  return `${(size / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatWhen(value: string | null): string {
  if (!value) {
    return "—";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "—";
  }
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

const STATUS_LABELS: Record<string, string> = {
  uploaded: "Uploaded",
  pending: "Queued",
  extracting: "Extracting text",
  chunking: "Chunking",
  embedding: "Embedding",
  indexing: "Indexing",
  completed: "Indexed",
  failed: "Failed",
  processing: "Processing",
};

export function statusLabel(status: string): string {
  return STATUS_LABELS[status] || status;
}

export function isProcessing(status: string): boolean {
  return ["uploaded", "pending", "extracting", "chunking", "embedding", "indexing"].includes(status);
}
