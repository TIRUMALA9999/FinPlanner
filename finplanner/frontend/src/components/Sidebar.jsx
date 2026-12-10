import SidebarMenu from "./SidebarMenu";
import SidebarTotal from "./SidebarTotal";
import { useNavigate } from "react-router-dom";
import { logout } from "../services/authService";
import { menuItems, sidebarTotalName } from "../data/mockData";

export default function Sidebar() {
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login");
}
  return (
    <aside className="sidebar">
      <SidebarMenu menuItems={menuItems} />
      <SidebarTotal label={sidebarTotalName} />
      <button className="logout-btn" onClick={handleLogout}>Logout</button>
    </aside>
  );
}

