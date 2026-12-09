import { useDashboard } from "../context/DashboardContext";
import { formatCurrency } from "../utils/formatCurrency";

export default function SidebarTotal({ label }) {
  const { totalBalance } = useDashboard();

  return (
    <div className="sidebar-total">
      <p>{label}</p>
      <span className="sidebar-total-amount"><strong>{formatCurrency(totalBalance)}</strong></span>
    </div>
  );
}