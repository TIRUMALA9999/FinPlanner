import SidebarMenu from "./SidebarMenu";
import SidebarTotal from "./SidebarTotal";

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <SidebarMenu />
      <SidebarTotal />
    </aside>
  );
}
