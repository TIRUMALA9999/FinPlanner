const API_BASE = "http://localhost:8000";

export async function getTransactions(page = 1, limit = 10) {
  const res = await fetch(`${API_BASE}/api/transactions?page=${page}&limit=${limit}`);
  if (!res.ok) {
    throw new Error("Failed to fetch transactions");
  }
  return res.json();
}

export async function createTransaction(data) {
  const res = await fetch(`${API_BASE}/api/transactions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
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
  });
  if (!res.ok) {
    throw new Error("Failed to delete transaction");
  }
  return res.json();
}