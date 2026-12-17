import { API_BASE } from "../config";

const JWT_PATTERN = /^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/;

export function saveToken(token) {
  if (typeof token !== "string" || !JWT_PATTERN.test(token)) {
    throw new Error("Invalid token received from server");
  }
  localStorage.setItem("token", token);
}

export async function login(email, password) {
  const res = await fetch(`${API_BASE}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    throw new Error("Invalid email or password");
  }
  return res.json();
}

export async function register(email, password) {
  const res = await fetch(`${API_BASE}/api/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || "Registration failed");
  }
  return res.json();
}

export function getAuthHeaders() {
  const token = localStorage.getItem("token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

// Exchange the current (still valid) token for a fresh one.
// Returns true on success, false if the session is no longer valid.
export async function refreshToken() {
  try {
    const res = await fetch(`${API_BASE}/api/auth/refresh`, {
      method: "POST",
      headers: getAuthHeaders(),
    });
    if (!res.ok) return false;
    const data = await res.json();
    saveToken(data.access_token);
    return true;
  } catch {
    return false;
  }
}

export function logout() {
  localStorage.removeItem("token");
  localStorage.removeItem("lastActivity");
}

// Milliseconds until the JWT expires. 0 = already expired / no token.
export function msUntilExpiry() {
  const token = localStorage.getItem("token");
  if (!token) return 0;
  try {
    const payload = JSON.parse(atob(token.split(".")[1]));
    if (!payload.exp) return 0;
    return payload.exp * 1000 - Date.now();
  } catch {
    return 0;
  }
}