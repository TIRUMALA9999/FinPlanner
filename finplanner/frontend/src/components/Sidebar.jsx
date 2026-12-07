import SidebarMenu from "./SidebarMenu";
import SidebarTotal from "./SidebarTotal";
import { menuItems } from "../data/mockData";

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <SidebarMenu menuItems={menuItems} />
      <SidebarTotal />
    </aside>
  );
}