import { api } from "./api";
import type { AppSettings, DependencyReport, ModelCatalog } from "../types/api";

export async function fetchSettings(): Promise<AppSettings> {
  const response = await api.get<AppSettings>("/api/settings/");
  return response.data;
}

export async function updateSettings(patch: Partial<AppSettings>): Promise<AppSettings> {
  const response = await api.patch<AppSettings>("/api/settings/", patch);
  return response.data;
}

export async function fetchModels(): Promise<ModelCatalog> {
  const response = await api.get<ModelCatalog>("/api/settings/models/");
  return response.data;
}

export async function fetchDependencies(): Promise<DependencyReport> {
  const response = await api.get<DependencyReport>("/api/health/dependencies/");
  return response.data;
}
