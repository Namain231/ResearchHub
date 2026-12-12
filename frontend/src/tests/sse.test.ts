import { describe, expect, it } from "vitest";
import { emptyStreamState, parseSseBuffer, reduceStream } from "../utils/sse";
import { formatBytes, statusLabel } from "../utils/format";

describe("sse", () => {
  it("parses events that arrive in pieces", () => {
    const first = parseSseBuffer('event: token\ndata: {"text": "Hi"}\n\nevent: token\ndata: {"te');
    expect(first.events).toHaveLength(1);
    expect(JSON.parse(first.events[0].data).text).toBe("Hi");
    const second = parseSseBuffer(`${first.rest}xt": "!"}\n\n`);
    expect(JSON.parse(second.events[0].data).text).toBe("!");
  });

  it("keeps a completed answer and refuses to save an error", () => {
    let state = emptyStreamState();
    state = reduceStream(state, { event: "token", data: JSON.stringify({ text: "Partial" }) });
    state = reduceStream(state, { event: "error", data: JSON.stringify({ detail: "Ollama stopped." }) });
    expect(state.saved).toBe(false);
    expect(state.text).toBe("Partial");
    expect(state.error).toBe("Ollama stopped.");

    const done = reduceStream(emptyStreamState(), {
      event: "done",
      data: JSON.stringify({
        conversation_id: "conv",
        message: {
          content: "The limitation is dataset size.",
          citations: [
            {
              chunk_id: "c1",
              document_id: "d1",
              document_title: "Alpha",
              page_number: 2,
              excerpt: "dataset size",
              score: 0.9,
            },
          ],
          timings: { total_ms: 10 },
        },
      }),
    });
    expect(done.saved).toBe(true);
    expect(done.citations[0].page_number).toBe(2);
  });
});

describe("format", () => {
  it("formats sizes and status labels", () => {
    expect(formatBytes(1536)).toBe("1.5 KB");
    expect(statusLabel("embedding")).toBe("Embedding");
  });
});
