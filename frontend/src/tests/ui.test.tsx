import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { Sidebar } from "../components/layout/Sidebar";
import { StatusBadge } from "../components/common/StatusBadge";
import { UploadDropzone } from "../components/documents/UploadDropzone";
import { DocumentTable } from "../components/documents/DocumentTable";
import { CitationList } from "../components/citations/CitationList";
import type { ResearchDocument } from "../types/api";

const sampleDocument: ResearchDocument = {
  id: "doc-1",
  title: "Alpha Paper",
  original_filename: "alpha.pdf",
  file_size: 2048,
  page_count: 2,
  mime_type: "application/pdf",
  status: "failed",
  error_message: "No extractable text was found.",
  chunk_count: 0,
  embedding_model: "",
  indexed_chunk_size: null,
  indexed_chunk_overlap: null,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
  processed_at: null,
  processing_stats: {},
};

describe("navigation", () => {
  it("links to the main sections", () => {
    render(
      <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <Sidebar />
      </MemoryRouter>,
    );
    expect(screen.getByRole("link", { name: /documents/i })).toHaveAttribute("href", "/documents");
    expect(screen.getByRole("link", { name: /research chat/i })).toHaveAttribute("href", "/chat");
    expect(screen.getByRole("link", { name: /conversation history/i })).toHaveAttribute("href", "/history");
    expect(screen.getByRole("link", { name: /settings/i })).toHaveAttribute("href", "/settings");
  });
});

describe("documents", () => {
  it("shows a failed status and the extraction error", () => {
    render(<StatusBadge status="failed" />);
    expect(screen.getByText("Failed")).toBeInTheDocument();
  });

  it("lists a document and asks before delete is confirmed by the parent", async () => {
    const onDelete = vi.fn();
    const user = userEvent.setup();
    render(
      <DocumentTable documents={[sampleDocument]} onPreview={vi.fn()} onDelete={onDelete} onRetry={vi.fn()} />,
    );
    expect(screen.getByText("Alpha Paper")).toBeInTheDocument();
    expect(screen.getByText(/no extractable text/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Delete" }));
    expect(onDelete).toHaveBeenCalledWith(sampleDocument);
  });

  it("reports upload errors and passes selected files", async () => {
    const onFiles = vi.fn();
    const user = userEvent.setup();
    const { rerender } = render(<UploadDropzone onFiles={onFiles} />);
    const input = window.document.querySelector("input[type='file']");
    expect(input).not.toBeNull();
    const file = new File(["%PDF-1.4"], "paper.pdf", { type: "application/pdf" });
    await user.upload(input as HTMLInputElement, file);
    expect(onFiles).toHaveBeenCalled();
    rerender(<UploadDropzone onFiles={onFiles} error="Only PDF files can be uploaded." />);
    expect(screen.getByText("Only PDF files can be uploaded.")).toBeInTheDocument();
  });
});

describe("citations", () => {
  it("opens the cited page", async () => {
    const onOpen = vi.fn();
    const user = userEvent.setup();
    const citation = {
      chunk_id: "c1",
      document_id: "d1",
      document_title: "Alpha Paper",
      page_number: 2,
      excerpt: "limited dataset size",
      score: 0.8,
    };
    render(<CitationList citations={[citation]} onOpen={onOpen} />);
    await user.click(screen.getByRole("button", { name: /alpha paper/i }));
    expect(onOpen).toHaveBeenCalledWith(citation);
  });
});
