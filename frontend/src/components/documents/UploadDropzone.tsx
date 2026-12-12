import { useState } from "react";
import { Upload } from "lucide-react";

export function UploadDropzone({
  disabled,
  error,
  onFiles,
}: {
  disabled?: boolean;
  error?: string;
  onFiles: (files: File[]) => void;
}) {
  const [dragging, setDragging] = useState(false);

  return (
    <div>
      <label
        className={`card flex cursor-pointer flex-col items-center gap-2 border-dashed px-6 py-8 text-center ${
          dragging ? "border-accent" : ""
        } ${disabled ? "opacity-60" : ""}`}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          if (!disabled) {
            onFiles(Array.from(event.dataTransfer.files));
          }
        }}
      >
        <Upload size={20} aria-hidden="true" />
        <span className="text-sm">Drop PDFs here or browse</span>
        <span className="text-xs text-muted">Multiple files are uploaded together. Only PDF content is accepted.</span>
        <input
          className="sr-only"
          type="file"
          accept="application/pdf,.pdf"
          multiple
          disabled={disabled}
          onChange={(event) => {
            onFiles(Array.from(event.target.files || []));
            event.target.value = "";
          }}
        />
      </label>
      {error ? <p className="mt-2 text-sm text-danger">{error}</p> : null}
    </div>
  );
}
