import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "",
  withCredentials: true,
});

function readCookie(name: string): string {
  const prefix = `${name}=`;
  for (const part of document.cookie.split(";")) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return "";
}

api.interceptors.request.use((config) => {
  const token = readCookie("csrftoken");
  if (token) {
    config.headers.set("X-CSRFToken", token);
  }
  return config;
});

export async function ensureCsrf(): Promise<void> {
  try {
    await api.get("/api/health/");
  } catch (error) {
    if (axios.isAxiosError(error) && error.response) {
      return;
    }
    throw error;
  }
}

export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string" && detail) {
      return detail;
    }
    if (error.response) {
      return `Request failed (${error.response.status}).`;
    }
    return "The local API is not reachable.";
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return "Something went wrong.";
}

export function fieldErrors(error: unknown): Record<string, string> {
  if (!axios.isAxiosError(error)) {
    return {};
  }
  const errors = error.response?.data?.errors;
  if (!errors || typeof errors !== "object") {
    return {};
  }
  const result: Record<string, string> = {};
  for (const [key, value] of Object.entries(errors)) {
    result[key] = Array.isArray(value) ? String(value[0]) : String(value);
  }
  return result;
}
