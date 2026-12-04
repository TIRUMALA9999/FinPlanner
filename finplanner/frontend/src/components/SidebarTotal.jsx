import { totalBalance } from "../data/mockData";
import { sidebarTotalName } from "../data/mockData";

export default function SidebarTotal() {
  return (
    <div className="sidebar-total">
      <p>{sidebarTotalName}</p>
      <span className="sidebar-total-amount"><strong>€{totalBalance.toLocaleString("de-DE")}</strong></span>
    </div>
  );
}