import { getAuthHeaders } from "./authService";
import { API_BASE } from "../config";

export async function getTransactions(page = 1, limit = 10) {
  const res = await fetch(`${API_BASE}/api/transactions?page=${page}&limit=${limit}`, {
    headers: getAuthHeaders(),
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error("Failed to fetch transactions");
  }
  return res.json();
}

export async function createTransaction(data) {
  const res = await fetch(`${API_BASE}/api/transactions`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...getAuthHeaders() },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    throw new Error("Failed to create transaction");
  }
  return res.json();
}

export async function deleteTransaction(id) {
  const res = await fetch(`${API_BASE}/api/transactions/${id}`, {
    method: "DELETE",
    headers: getAuthHeaders(),
  });
  if (!res.ok) {
    throw new Error("Failed to delete transaction");
  }
  return res.json();
}