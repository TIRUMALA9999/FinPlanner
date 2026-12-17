import { useCallback, useEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import DashboardContext from "../context/DashboardContext";
import { getDashboardData } from "../services/dashboardService";

export default function MainLayout() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const refreshDashboard = useCallback(async () => {
    try {
      const fresh = await getDashboardData();
      setData(fresh);
    } catch (e) {
      setError(e.message);
    }
  }, []);

    // eslint-disable-next-line react-hooks/set-state-in-effect -- data fetch on mount
  useEffect(() => { refreshDashboard(); }, [refreshDashboard]);

  const totalBalance = data ? data.totalBalance : 0;

  return (
    <DashboardContext.Provider value={{ data, totalBalance, error, refreshDashboard }}>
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