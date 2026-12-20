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

export async function getAgentMediaObjectUrl(url) {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: getAuthHeaders(),
  });

  if (!res.ok) throw new Error(await errorMessage(res));

  const blob = await res.blob();
  return URL.createObjectURL(blob);
}