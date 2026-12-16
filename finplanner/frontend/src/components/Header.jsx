import { Link } from "react-router-dom";
import { FiHelpCircle, FiMenu, FiSettings, FiUser } from "react-icons/fi";
import { appName } from "../data/mockData";

export default function Header({ onMenuClick }) {
  return (
    <header className="header">
      <div className="header-left">
        <button className="menu-toggle" onClick={onMenuClick} title="Toggle sidebar" aria-label="Toggle sidebar">
          <FiMenu />
        </button>
        <Link to="/" className="logo">{appName}</Link>
      </div>
      <div className="header-icons">
        <FiUser className="header-icon" />
        <FiHelpCircle className="header-icon" />
        <FiSettings className="header-icon" />
      </div>
    </header>
  );
}