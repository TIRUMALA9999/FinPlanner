import { useEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import DashboardContext from "../context/DashboardContext";
import { getDashboardData } from "../services/dashboardService";

export default function MainLayout() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  useEffect(() => {
    getDashboardData()
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  const totalBalance = data ? data.totalBalance : 0;

  return (
    <DashboardContext.Provider value={{ data, totalBalance, error }}>
      <div className="app-shell">
        <Header onMenuClick={() => setSidebarOpen((open) => !open)} />
        <div className="app-layout">
          {sidebarOpen && <Sidebar />}
          <Outlet />
        </div>
      </div>
    </DashboardContext.Provider>
  );
}