

import {
  FiCreditCard,
  FiFolder,
  FiTrendingUp,
  FiPieChart,
  FiFileText,
  FiBarChart2,
  FiCalendar,
  FiUsers,
  FiHome
} from "react-icons/fi";

import { FaRobot } from "react-icons/fa6";

export const accounts = [
  { id: 1, name: "Bank Account", balance: 23826 },
  { id: 2, name: "Vaults", balance: 34109 },
  { id: 3, name: "Cash", balance: 10320 },
];

export const totalBalance = accounts.reduce((sum, a) => sum + a.balance, 0);

export const upcomingTransactions = [
  { id: 1, date: "14/11/23", amount: 2011, name: "Company Co.", tag: "Stocks" },
  { id: 2, date: "14/11/23", amount: 198, name: "Acme", tag: "Subscription" },
  { id: 3, date: "15/11/23", amount: -690, name: "Streamio", tag: "Supplier" },
  {
    id: 4,
    date: "15/11/23",
    amount: 1380,
    name: "Company Co.",
    tag: "Supplier",
  },
  {
    id: 5,
    date: "15/11/23",
    amount: -8900,
    name: "Company Co.",
    tag: "Investment",
  },
];

export const inflowIncome = [
  { label: "1/23", income: 55, expenses: 30 },
  { label: "2/23", income: 70, expenses: 40 },
  { label: "3/23", income: 85, expenses: 45 },
  { label: "4/23", income: 65, expenses: 35 },
  { label: "5/23", income: 90, expenses: 50 },
  { label: "6/23", income: 75, expenses: 40 },
  { label: "7/23", income: 60, expenses: 30 },
  { label: "8/23", income: 80, expenses: 45 },
  { label: "1/22", income: 70, expenses: 35 },
  { label: "2/22", income: 95, expenses: 55 },
  { label: "3/22", income: 85, expenses: 45 },
  { label: "4/22", income: 75, expenses: 40 },
  { label: "5/22", income: 65, expenses: 35 },
  { label: "6/22", income: 70, expenses: 40 },
];

export const quickAccess = [
  "Account",
  "Projects",
  "Forecast",
  "Money & Cashflow",
];

export const dashboardHeading = "Welcome!";

export const appName = "FinPlanner";

export const nameTotal = "Total";

export const legendNames = ["Income", "Expenses"];

export const sidebarTotalName = "Total on my account";

export const icons = {
  Account: <FiCreditCard />,
  Projects: <FiFolder />,
  Forecast: <FiTrendingUp />,
  "Money & Cashflow": <FiPieChart />,
};

export const errorName = "Error.";

export const loadName = "Loading..";

export const TAG_STYLES = {
  Stocks: "tag-stocks",
  Subscription: "tag-subscription",
  Supplier: "tag-supplier",
  Investment: "tag-investment",
};

export const menuItems = [
  { label: "Home", path: "/", icon: <FiHome /> },
  {
    label: "Transactions",
    path: "/transactions",
    icon: <span className="euro-icon">€</span>,
  },
  { label: "Invoices", path: "/invoices", icon: <FiFileText /> },
  { label: "Reports", path: "/reports", icon: <FiBarChart2 /> },
  { label: "Calendar", path: "/calendar", icon: <FiCalendar /> },
  { label: "Company and users", path: "/company", icon: <FiUsers /> },
  { label: "AI Agents", path: "/Agents", icon: <FaRobot /> },
  {label: "Knowledge Base", path: "/knowledge-base", icon: <FiFileText /> },
];


