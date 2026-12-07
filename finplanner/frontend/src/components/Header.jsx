import { Link } from "react-router-dom";
import { FiUser, FiHelpCircle, FiSettings } from "react-icons/fi";
import { appName } from "../data/mockData";

export default function Header() {
  return (
    <header className="header">
      <Link to="/" className="logo">
        {appName}
      </Link>
      <div className="header-icons">
        <FiUser className="header-icon" />
        <FiHelpCircle className="header-icon" />
        <FiSettings className="header-icon" />
      </div>
    </header>
  );
}
