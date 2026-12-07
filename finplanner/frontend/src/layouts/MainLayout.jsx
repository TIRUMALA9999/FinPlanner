import { Outlet } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";

export default function MainLayout() {
  return (
    <div className="app-shell">
      <Header />
      <div className="app-layout">
        <Sidebar />
        <Outlet />
      </div>
    </div>
  );
}
