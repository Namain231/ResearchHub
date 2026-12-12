export interface SseEvent {
  event: string;
  data: string;
}

export function parseSseBuffer(buffer: string): { events: SseEvent[]; rest: string } {
  const parts = buffer.split(/\r?\n\r?\n/);
  const rest = parts.pop() ?? "";
  const events: SseEvent[] = [];
  for (const part of parts) {
    if (!part.trim()) {
      continue;
    }
    let event = "message";
    const dataLines: string[] = [];
    for (const line of part.split(/\r?\n/)) {
      if (!line || line.startsWith(":")) {
        continue;
      }
      if (line.startsWith("event:")) {
        event = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trim());
      }
    }
    if (dataLines.length) {
      events.push({ event, data: dataLines.join("\n") });
    }
  }
  return { events, rest };
}

export interface StreamState {
  text: string;
  done: boolean;
  error: string;
  saved: boolean;
  conversationId: string;
  citations: Array<{
    chunk_id: string;
    document_id: string;
    document_title: string;
    page_number: number;
    excerpt: string;
    score: number;
  }>;
  timings: Record<string, number> | null;
}

export function emptyStreamState(): StreamState {
  return {
    text: "",
    done: false,
    error: "",
    saved: false,
    conversationId: "",
    citations: [],
    timings: null,
  };
}

export function reduceStream(state: StreamState, event: SseEvent): StreamState {
  if (event.event === "token") {
    const payload = JSON.parse(event.data) as { text?: string };
    return { ...state, text: state.text + (payload.text || "") };
  }
  if (event.event === "done") {
    const payload = JSON.parse(event.data) as {
      conversation_id: string;
      message: { content: string; citations: StreamState["citations"]; timings: Record<string, number> | null };
      timings?: Record<string, number>;
    };
    return {
      ...state,
      text: payload.message.content,
      citations: payload.message.citations || [],
      timings: payload.message.timings || payload.timings || null,
      conversationId: payload.conversation_id,
      done: true,
      saved: true,
      error: "",
    };
  }
  if (event.event === "error") {
    const payload = JSON.parse(event.data) as { detail?: string };
    return { ...state, error: payload.detail || "Answer generation failed.", done: true, saved: false };
  }
  return state;
}
