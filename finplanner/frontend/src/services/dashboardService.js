import { getAuthHeaders } from "./authService";

const API_BASE = "http://localhost:8000";
export async function getDashboardData() {
  const res = await fetch(`${API_BASE}/api/dashboard`, {headers: getAuthHeaders()});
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

/*export async function getAccounts() {
  await delay(300);
  return accounts;
}

export async function getUpcomingTransactions() {
  await delay(300);
  return upcomingTransactions;
}*/
