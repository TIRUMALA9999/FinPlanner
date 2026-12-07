import { totalBalance } from "../data/mockData";
import { sidebarTotalName } from "../data/mockData";
import { formatCurrency } from "../utils/formatCurrency";

export default function SidebarTotal() {
  return (
    <div className="sidebar-total">
      <p>{sidebarTotalName}</p>
      <span className="sidebar-total-amount">
        <strong>{formatCurrency(totalBalance)}</strong>
      </span>
    </div>
  );
}
