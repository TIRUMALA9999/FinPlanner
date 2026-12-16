import { getAuthHeaders } from "./authService";
import { API_BASE } from "../config";

export async function getDashboardData() {
  const res = await fetch(`${API_BASE}/api/dashboard`, {
    headers: getAuthHeaders(),
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error("Failed to load dashboard");
  }
  const data = await res.json();
  return {
    dashboardHeading: data.heading,
    accounts: data.accounts,
    totalBalance: data.totalBalance,
    upcomingTransactions: data.upcomingTransactions,
    inflowIncome: data.inflowIncome,
    quickAccess: data.quickAccess,
  };
}