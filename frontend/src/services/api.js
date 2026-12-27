const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

function buildUrl(path) {
  return API_BASE ? `${API_BASE}${path}` : path;
}

export async function sendChatMessage({ question, conversationId, requestId }) {
  const res = await fetch(buildUrl("/api/chat"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      conversation_id: conversationId || null,
      request_id: requestId || null,
    }),
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) message = err.detail;
    } catch {
      
    }
    throw new Error(message);
  }

  return res.json();
}

export async function streamChatMessage({
  question,
  conversationId,
  onToken,
  onDone,
  onError,
}) {
  const res = await fetch(buildUrl("/api/chat/stream"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      conversation_id: conversationId || null,
    }),
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) message = err.detail;
    } catch {

    }
    throw new Error(message);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split("\n\n");
    buffer = frames.pop() || "";

    for (const frame of frames) {
      const lines = frame.split("\n");
      let eventType = "message";
      let dataRaw = "";

      for (const line of lines) {
        if (line.startsWith("event:")) {
          eventType = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataRaw += line.slice(5).trim();
        }
      }

      if (!dataRaw) continue;
      const parsed = JSON.parse(dataRaw);

      if (eventType === "token" && onToken) onToken(parsed);
      if (eventType === "done" && onDone) onDone(parsed);
      if (eventType === "error" && onError) onError(parsed.detail || "Streaming error");
    }
  }
}

export async function fetchEvalResults() {
  const res = await fetch(buildUrl("/api/eval/results"));
  if (!res.ok) {
    throw new Error(`Unable to load evaluation results (${res.status})`);
  }
  return res.json();
}