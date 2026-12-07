import { NavLink } from "react-router-dom";

export default function SidebarMenu({ menuItems }) {
  return (
    <nav>
      {menuItems.map((item) => (
        <NavLink key={item.path} to={item.path} className="menu-item">
          <span className="menu-icon-sidebar">{item.icon}</span>
          {item.label}
        </NavLink>
      ))}
    </nav>
  );
}