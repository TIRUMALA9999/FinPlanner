import { API_BASE } from "../config";
import { getAuthHeaders } from "./authService";

async function errorMessage(res) {
  if (res.status === 401) {
    return "Session expired. Please login again.";
  }

  try {
    const body = await res.json();
    if (typeof body.detail === "string") return body.detail;
  } catch {
    // Non-JSON error body.
  }

  return "Agent request failed. Check the backend is running.";
}

export async function getAgentPlan(prompt, signal) {
  const res = await fetch(`${API_BASE}/api/agent/plan`, {
    method: "POST",
    headers: {
      ...getAuthHeaders(),
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ prompt }),
    signal,
  });

  if (!res.ok) throw new Error(await errorMessage(res));
  return res.json();
}

export async function askAgent(prompt, signal) {
  const res = await fetch(`${API_BASE}/api/agent/chat`, {
    method: "POST",
    headers: {
      ...getAuthHeaders(),
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ prompt }),
    signal,
  });

  if (!res.ok) throw new Error(await errorMessage(res));
  return res.json();
}

export async function streamAgent(prompt, signal, onEvent, file = null) {
  let url = `${API_BASE}/api/agent/chat/stream`;
  let headers = {
    ...getAuthHeaders(),
    "Content-Type": "application/json",
  };
  let body = JSON.stringify({ prompt });

  if (file) {
    const formData = new FormData();
    formData.append("prompt", prompt);
    formData.append("file", file);
    url = `${API_BASE}/api/agent/chat/stream/attachment`;
    headers = getAuthHeaders();
    body = formData;
  }

  const res = await fetch(url, {
    method: "POST",
    headers,
    body,
    signal,
  });

  if (!res.ok) throw new Error(await errorMessage(res));
  if (!res.body) throw new Error("Streaming is not supported.");

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let finalResult = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      if (!line.trim()) continue;
      const event = JSON.parse(line);
      onEvent(event);
      if (event.type === "done") finalResult = event.result;
      if (event.type === "error") throw new Error(event.message);
    }
  }

  if (buffer.trim()) {
    const event = JSON.parse(buffer);
    onEvent(event);
    if (event.type === "done") finalResult = event.result;
    if (event.type === "error") throw new Error(event.message);
  }

  if (!finalResult) {
    throw new Error("Agent stream ended without a final result.");
  }

  return finalResult;
}

export async function sendAgentFeedback(feedback) {
  const res = await fetch(`${API_BASE}/api/agent/feedback`, {
    method: "POST",
    headers: {
      ...getAuthHeaders(),
      "Content-Type": "application/json",
    },
    body: JSON.stringify(feedback),
  });

  if (!res.ok) throw new Error(await errorMessage(res));
  return res.json();
}

export async function getAgentMediaObjectUrl(url) {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: getAuthHeaders(),
  });

  if (!res.ok) throw new Error(await errorMessage(res));

  const blob = await res.blob();
  return URL.createObjectURL(blob);
}

export async function confirmAgentTransaction(proposal) {
  const res = await fetch(
    `${API_BASE}/api/agent/transactions/confirm`,
    {
      method: "POST",
      headers: {
        ...getAuthHeaders(),
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        idempotency_key: proposal.idempotency_key,
        date: proposal.date,
        amount: proposal.amount,
        name: proposal.name,
        tag: proposal.tag,
        account_id: proposal.account_id,
      }),
    },
  );

  if (!res.ok) throw new Error(await errorMessage(res));
  return res.json();
}

export async function undoAgentTransaction(transactionId) {
  const res = await fetch(
    `${API_BASE}/api/agent/transactions/${transactionId}`,
    {
      method: "DELETE",
      headers: getAuthHeaders(),
    },
  );

  if (!res.ok) throw new Error(await errorMessage(res));
  return res.json();
}