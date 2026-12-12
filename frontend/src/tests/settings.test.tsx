import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { SettingsPage } from "../pages/SettingsPage";
import { updateSettings } from "../services/settings";

vi.mock("../services/settings", () => ({
  fetchSettings: vi.fn(async () => ({
    llm_model: "llama3.2",
    embedding_model: "sentence-transformers/all-MiniLM-L6-v2",
    chunk_size: 1000,
    chunk_overlap: 150,
    retrieval_top_k: 5,
    similarity_threshold: 0.3,
    max_tokens: 1024,
    temperature: 0.2,
    embedding_dimension: 384,
    ollama_base_url: "http://127.0.0.1:11434",
    ollama_is_local: true,
    reindex_required: true,
    reindex_reasons: ["1 indexed document(s) used a different embedding model."],
    notes: ["Chunk size applies on the next index."],
  })),
  updateSettings: vi.fn(async () => ({})),
  fetchModels: vi.fn(async () => ({
    ollama_reachable: false,
    ollama_error: "Ollama is not reachable.",
    ollama_models: [],
    configured_llm: "llama3.2",
    configured_llm_installed: false,
    embedding_model: "sentence-transformers/all-MiniLM-L6-v2",
    embedding_dimension_expected: 384,
    embedding_cached: false,
    ollama_base_url: "http://127.0.0.1:11434",
    ollama_is_local: true,
  })),
  fetchDependencies: vi.fn(async () => ({
    status: "degraded",
    checks: {
      database: { ok: true, detail: "pgvector" },
      redis: { ok: false, detail: "down" },
      ollama: { ok: false, detail: "down" },
      embedding_model: { ok: false, detail: "not cached" },
    },
  })),
}));

vi.mock("../services/documents", () => ({
  reindexDocuments: vi.fn(),
}));

describe("settings", () => {
  beforeEach(() => {
    vi.mocked(updateSettings).mockClear();
  });

  it("warns when reindexing is required and submits the form", async () => {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const user = userEvent.setup();
    render(
      <QueryClientProvider client={client}>
        <SettingsPage />
      </QueryClientProvider>,
    );
    expect(await screen.findByText(/reindexing is required/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /save settings/i }));
    expect(updateSettings).toHaveBeenCalledWith(
      expect.objectContaining({ llm_model: "llama3.2", chunk_size: 1000 }),
    );
  });
});
