import { api } from "./api";
import type {
  DocumentListResponse,
  DocumentStats,
  ResearchDocument,
  UploadResponse,
} from "../types/api";

export async function fetchDocuments(params: {
  search?: string;
  status?: string;
  page?: number;
  pageSize?: number;
}): Promise<DocumentListResponse> {
  const response = await api.get<DocumentListResponse>("/api/documents/", {
    params: {
      search: params.search || undefined,
      status: params.status || undefined,
      page: params.page || 1,
      page_size: params.pageSize || 20,
    },
  });
  return response.data;
}

export async function fetchDocumentStats(): Promise<DocumentStats> {
  const response = await api.get<DocumentStats>("/api/documents/stats/");
  return response.data;
}

export async function uploadDocuments(files: File[]): Promise<UploadResponse> {
  const form = new FormData();
  for (const file of files) {
    form.append("files", file);
  }
  const response = await api.post<UploadResponse>("/api/documents/upload/", form);
  return response.data;
}

export async function deleteDocument(id: string): Promise<{ deleted: boolean; file_removed: boolean; detail: string }> {
  const response = await api.delete(`/api/documents/${id}/`);
  return response.data;
}

export async function retryDocument(id: string): Promise<ResearchDocument> {
  const response = await api.post<ResearchDocument>(`/api/documents/${id}/retry/`);
  return response.data;
}

export async function reindexDocuments(): Promise<{ queued: number }> {
  const response = await api.post<{ queued: number }>("/api/documents/reindex/");
  return response.data;
}

export function previewUrl(id: string): string {
  const base = import.meta.env.VITE_API_BASE_URL || "";
  return `${base}/api/documents/${id}/preview/`;
}
