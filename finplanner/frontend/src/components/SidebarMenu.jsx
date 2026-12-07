import { NavLink } from "react-router-dom";
import { FiFileText, FiBarChart2, FiCalendar, FiUsers } from "react-icons/fi";

const menuItems = [
  {
    label: "Transactions",
    path: "/transactions",
    icon: <span className="euro-icon">€</span>,
  },
  { label: "Invoices", path: "/invoices", icon: <FiFileText /> },
  { label: "Reports", path: "/reports", icon: <FiBarChart2 /> },
  { label: "Calendar", path: "/calendar", icon: <FiCalendar /> },
  { label: "Company and users", path: "/company", icon: <FiUsers /> },
];

export default function SidebarMenu() {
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
