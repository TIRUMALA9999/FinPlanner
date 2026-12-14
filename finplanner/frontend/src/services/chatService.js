import { API_BASE } from "../config";
import { getAuthHeaders } from "./authService";

async function readStream(res, onChunk, onSources) {
  const handleLine = (line) => {
    if (!line.trim()) return;
    const data = JSON.parse(line);
    if (data.sources) {
      if (onSources) onSources(data.sources);
    } else {
      onChunk(data);
    }
  };
  if (!res.ok) throw new Error("Request failed");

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
  if (!res.ok) throw new Error("Ollama is not available");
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
  if (!res.ok) throw new Error("Upload failed");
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