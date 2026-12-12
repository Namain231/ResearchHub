import { readCookie } from "./csrf";
import { parseSseBuffer, type SseEvent } from "../utils/sse";

export interface ChatRequest {
  conversation_id?: string | null;
  question: string;
  document_ids?: string[];
}

export async function streamChat(
  payload: ChatRequest,
  onEvent: (event: SseEvent) => void,
  signal: AbortSignal,
): Promise<void> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const token = readCookie("csrftoken");
  if (token) {
    headers["X-CSRFToken"] = token;
  }
  const base = import.meta.env.VITE_API_BASE_URL || "";
  const response = await fetch(`${base}/api/chat/stream/`, {
    method: "POST",
    credentials: "include",
    headers,
    body: JSON.stringify(payload),
    signal,
  });
  if (!response.ok) {
    let detail = `Request failed (${response.status}).`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) {
        detail = body.detail;
      }
    } catch {
      // The error body was not JSON.
    }
    throw new Error(detail);
  }
  if (!response.body) {
    throw new Error("The server did not return a stream.");
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) {
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    const parsed = parseSseBuffer(buffer);
    buffer = parsed.rest;
    for (const event of parsed.events) {
      onEvent(event);
    }
  }
  if (buffer.trim()) {
    const parsed = parseSseBuffer(`${buffer}\n\n`);
    for (const event of parsed.events) {
      onEvent(event);
    }
  }
}
