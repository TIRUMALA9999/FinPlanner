import { API_BASE } from "../config";
import { getAuthHeaders } from "./authService";

// Turn an HTTP error into a message that says what actually happened,
// instead of one generic message for every failure.
async function errorMessage(res) {
  if (res.status === 401) return "Session expired. Please login again.";
  try {
    const body = await res.json();
    if (typeof body.detail === "string") return body.detail;
    if (body.detail && body.detail.message) return body.detail.message;
  } catch {
    // Non-JSON error body — fall through to the generic message.
  }
  return "Request failed. Check the backend is running.";
}

async function readStream(res, onChunk, onSources) {
  const handleLine = (line) => {
    if (!line.trim()) return;
    const data = JSON.parse(line);
    if (data.sources) {
      if (onSources) onSources(data.sources, data.trace_id);
    } else {
      onChunk(data);
    }
  };
  if (!res.ok) throw new Error(await errorMessage(res));

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop();

    for (const line of lines) {
      handleLine(line);
    }
  }

  handleLine(buffer);
}

export async function sendChat(prompt) {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { ...getAuthHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify({ prompt }),
  });
  if (!res.ok) throw new Error(await errorMessage(res));
  return res.json();
}

export async function streamChat(prompt, onChunk, onSources) {
  const res = await fetch(`${API_BASE}/api/chat/stream`, {
    method: "POST",
    headers: { ...getAuthHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify({ prompt }),
  });
  await readStream(res, onChunk, onSources);
}

export async function uploadDocument(file) {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE}/api/chat/document`, {
    method: "POST",
    headers: { ...getAuthHeaders() },
    body: formData,
  });
  if (!res.ok) throw new Error(await errorMessage(res));
  return res.json();
}

export async function askDocument(file, prompt, onChunk) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("prompt", prompt);

  const res = await fetch(`${API_BASE}/api/chat/document/ask`, {
    method: "POST",
    headers: { ...getAuthHeaders() },
    body: formData,
  });
  await readStream(res, onChunk);
}

export async function sendFeedback(traceId, rating, question, answer) {
  const res = await fetch(`${API_BASE}/api/chat/feedback`, {
    method: "POST",
    headers: { ...getAuthHeaders(), "Content-Type": "application/json" },
    body: JSON.stringify({ trace_id: traceId, rating, question, answer }),
  });
  if (!res.ok) throw new Error(await errorMessage(res));
  return res.json();
}

export async function listDocuments() {
  const res = await fetch(`${API_BASE}/api/chat/documents`, {
    headers: { ...getAuthHeaders() },
  });
  if (!res.ok) throw new Error(await errorMessage(res));
  return res.json();
}

export async function deleteDocument(filename) {
  const res = await fetch(
    `${API_BASE}/api/chat/document/${encodeURIComponent(filename)}`,
    { method: "DELETE", headers: { ...getAuthHeaders() } }
  );
  if (!res.ok) throw new Error(await errorMessage(res));
  return res.json();
}