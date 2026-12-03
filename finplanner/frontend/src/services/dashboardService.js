import {
  accounts,
  totalBalance,
  upcomingTransactions,
  inflowIncome,
  quickAccess,
} from "../data/mockData";

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export async function getDashboardData() {
  await delay(300); // real API laaga konchem delay
  return { accounts, totalBalance, upcomingTransactions, inflowIncome, quickAccess };
}

export async function getAccounts() {
  await delay(300);
  return accounts;
}

export async function getUpcomingTransactions() {
  await delay(300);
  return upcomingTransactions;
}