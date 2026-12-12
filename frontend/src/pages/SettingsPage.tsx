import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchDependencies, fetchModels, fetchSettings, updateSettings } from "../services/settings";
import { reindexDocuments } from "../services/documents";
import { errorMessage, fieldErrors } from "../services/api";
import { Alert } from "../components/common/Alert";
import type { AppSettings } from "../types/api";

type SettingField = "llm_model" | "embedding_model" | "chunk_size" | "chunk_overlap" | "retrieval_top_k" | "similarity_threshold" | "temperature" | "max_tokens";

const FIELDS: Array<{ key: SettingField; label: string; step?: string; help: string }> = [
  { key: "llm_model", label: "Ollama model", help: "Must already be pulled locally. Example: llama3.2" },
  { key: "embedding_model", label: "Embedding model", help: "Must output the configured dimension." },
  { key: "chunk_size", label: "Chunk size", help: "Characters per chunk. Applies on the next index." },
  { key: "chunk_overlap", label: "Chunk overlap", help: "Overlap inside a page. Must be smaller than chunk size." },
  { key: "retrieval_top_k", label: "Retrieval top-k", help: "How many passages are retrieved." },
  { key: "similarity_threshold", label: "Similarity threshold", step: "0.01", help: "Minimum cosine similarity. Higher is stricter." },
  { key: "temperature", label: "Temperature", step: "0.1", help: "Lower values stay closer to the excerpts." },
  { key: "max_tokens", label: "Maximum output tokens", help: "Passed to Ollama as num_predict." },
];

export function SettingsPage() {
  const queryClient = useQueryClient();
  const settings = useQuery({ queryKey: ["settings"], queryFn: fetchSettings });
  const models = useQuery({ queryKey: ["models"], queryFn: fetchModels });
  const dependencies = useQuery({ queryKey: ["dependencies"], queryFn: fetchDependencies });
  const [form, setForm] = useState<Partial<AppSettings>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (settings.data) {
      setForm(settings.data);
    }
  }, [settings.data]);

  const save = useMutation({
    mutationFn: () =>
      updateSettings({
        llm_model: String(form.llm_model || ""),
        embedding_model: String(form.embedding_model || ""),
        chunk_size: Number(form.chunk_size),
        chunk_overlap: Number(form.chunk_overlap),
        retrieval_top_k: Number(form.retrieval_top_k),
        similarity_threshold: Number(form.similarity_threshold),
        temperature: Number(form.temperature),
        max_tokens: Number(form.max_tokens),
      }),
    onSuccess: async (data) => {
      setErrors({});
      setNotice("Settings saved.");
      queryClient.setQueryData(["settings"], data);
      await queryClient.invalidateQueries({ queryKey: ["models"] });
    },
    onError: (error: unknown) => {
      setNotice(errorMessage(error));
      setErrors(fieldErrors(error));
    },
  });

  const reindex = useMutation({
    mutationFn: reindexDocuments,
    onSuccess: (result) => setNotice(`Queued ${result.queued} document(s) for reindexing.`),
    onError: (error: unknown) => setNotice(errorMessage(error)),
  });

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-serif text-3xl">Settings</h1>
        <p className="mt-1 text-sm text-muted">These values are stored locally and used by the next question or indexing run.</p>
      </div>
      {notice ? <Alert tone={notice.includes("saved") || notice.startsWith("Queued") ? "ok" : "warn"}>{notice}</Alert> : null}
      {settings.data?.reindex_required ? (
        <Alert tone="warn">
          Reindexing is required. {settings.data.reindex_reasons.join(" ")}
        </Alert>
      ) : null}
      {settings.data && !settings.data.ollama_is_local ? (
        <Alert tone="warn">
          Ollama is configured at {settings.data.ollama_base_url}, which is not a local address. Prompts will be sent there.
        </Alert>
      ) : null}
      <form
        className="card grid gap-4 p-4 md:grid-cols-2"
        onSubmit={(event) => {
          event.preventDefault();
          save.mutate();
        }}
      >
        {FIELDS.map((field) => (
          <label key={field.key} className="text-sm">
            {field.label}
            <input
              className="field mt-1"
              value={form[field.key] ?? ""}
              step={field.step}
              onChange={(event) => setForm((current) => ({ ...current, [field.key]: event.target.value }))}
            />
            <span className="mt-1 block text-xs text-muted">{field.help}</span>
            {errors[field.key] ? <span className="mt-1 block text-xs text-danger">{errors[field.key]}</span> : null}
          </label>
        ))}
        <div className="md:col-span-2 flex flex-wrap gap-2">
          <button className="btn-primary" type="submit" disabled={save.isPending}>
            Save settings
          </button>
          <button className="btn-ghost" type="button" onClick={() => reindex.mutate()} disabled={reindex.isPending}>
            Reindex all documents
          </button>
        </div>
        <ul className="md:col-span-2 list-disc space-y-1 pl-5 text-xs text-muted">
          {(settings.data?.notes || []).map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
      </form>
      <section className="card p-4">
        <h2 className="font-serif text-lg">Local model availability</h2>
        {models.data ? (
          <div className="mt-2 space-y-2 text-sm">
            <p>{models.data.ollama_reachable ? "Ollama is reachable." : models.data.ollama_error}</p>
            <p>
              Configured model: {models.data.configured_llm}.{" "}
              {models.data.configured_llm_installed ? "Installed." : "Not installed."}
            </p>
            {models.data.ollama_models.length ? (
              <p>Installed models: {models.data.ollama_models.join(", ")}</p>
            ) : null}
            <p className="font-mono text-xs">ollama pull {models.data.configured_llm}</p>
            <p>
              Embedding model {models.data.embedding_model} expects dimension {models.data.embedding_dimension_expected}.{" "}
              {models.data.embedding_cached ? "Weights are cached locally." : "Weights are not cached yet. The first index downloads them from Hugging Face."}
            </p>
          </div>
        ) : (
          <p className="mt-2 text-sm text-muted">Checking models…</p>
        )}
      </section>
      <section className="card p-4">
        <h2 className="font-serif text-lg">Dependency checks</h2>
        <ul className="mt-2 space-y-1 text-sm">
          {dependencies.data
            ? Object.entries(dependencies.data.checks).map(([name, check]) => (
                <li key={name}>
                  <span className={check.ok ? "text-ok" : "text-warn"}>{check.ok ? "OK" : "Check"}</span> {name}: {check.detail}
                </li>
              ))
            : "Loading checks…"}
        </ul>
      </section>
    </div>
  );
}
