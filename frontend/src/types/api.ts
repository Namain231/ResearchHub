export type DocumentStatus =
  | "uploaded"
  | "pending"
  | "extracting"
  | "chunking"
  | "embedding"
  | "indexing"
  | "completed"
  | "failed";

export interface ProcessingStats {
  extract_ms?: number;
  chunk_ms?: number;
  embed_ms?: number;
  index_ms?: number;
  total_ms?: number;
  ocr_applied?: boolean;
  chunk_count?: number;
}

export interface ResearchDocument {
  id: string;
  title: string;
  original_filename: string;
  file_size: number;
  page_count: number | null;
  mime_type: string;
  status: DocumentStatus;
  error_message: string;
  chunk_count: number;
  embedding_model: string;
  indexed_chunk_size: number | null;
  indexed_chunk_overlap: number | null;
  created_at: string;
  updated_at: string;
  processed_at: string | null;
  processing_stats: ProcessingStats;
}

export interface DocumentListResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: ResearchDocument[];
}

export interface UploadRejection {
  filename: string;
  detail: string;
  existing_id?: string;
}

export interface UploadResponse {
  created: ResearchDocument[];
  rejected: UploadRejection[];
  detail?: string;
}

export interface DocumentStats {
  total: number;
  completed: number;
  processing: number;
  failed: number;
}

export interface Citation {
  chunk_id: string;
  document_id: string;
  document_title: string;
  page_number: number;
  excerpt: string;
  score: number;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations: Citation[];
  timings: Record<string, number> | null;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count?: number;
}

export interface ConversationDetail extends Conversation {
  messages: ChatMessage[];
}

export interface ConversationListResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: Conversation[];
}

export interface ChatResponse {
  conversation_id: string;
  user_message: ChatMessage;
  message: ChatMessage;
  timings: Record<string, number>;
}

export interface AppSettings {
  llm_model: string;
  embedding_model: string;
  chunk_size: number;
  chunk_overlap: number;
  retrieval_top_k: number;
  similarity_threshold: number;
  max_tokens: number;
  temperature: number;
  embedding_dimension: number;
  ollama_base_url: string;
  ollama_is_local: boolean;
  reindex_required: boolean;
  reindex_reasons: string[];
  notes: string[];
}

export interface ModelCatalog {
  ollama_reachable: boolean;
  ollama_error: string;
  ollama_models: string[];
  configured_llm: string;
  configured_llm_installed: boolean;
  embedding_model: string;
  embedding_dimension_expected: number;
  embedding_cached: boolean;
  ollama_base_url: string;
  ollama_is_local: boolean;
}

export interface DependencyCheck {
  ok: boolean;
  detail: string;
}

export interface DependencyReport {
  status: "ok" | "degraded";
  checks: {
    database: DependencyCheck;
    redis: DependencyCheck;
    ollama: DependencyCheck;
    embedding_model: DependencyCheck;
  };
}
