import { Link } from "react-router-dom";
import { FiUser, FiHelpCircle, FiSettings } from "react-icons/fi";
import {appName} from "../data/mockData"

export default function Header() {
  return (
    <header className="header">
      <Link to="/" className="logo">{appName}</Link>
      <div className="header-icons">
        <FiUser className="header-icon" size={20} />
        <FiHelpCircle className="header-icon" size={20} />
        <FiSettings className="header-icon" size={20} />
      </div>
    </header>
  );
}