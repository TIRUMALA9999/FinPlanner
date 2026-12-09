import { useEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import Header from "../components/Header";
import DashboardContext from "../context/DashboardContext";
import { getDashboardData } from "../services/dashboardService";

export default function MainLayout() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = () => {
      getDashboardData()
        .then(setData)
        .catch((e) => setError(e.message));
    };
    load();
    const timer = setInterval(load, 5000);
    return () => clearInterval(timer);
  }, []);

  const totalBalance = data ? data.totalBalance : 0;

  return (
    <DashboardContext.Provider value={{ data, totalBalance, error }}>
      <div className="app-shell">
        <Header />
        <div className="app-layout">
          <Sidebar />
          <Outlet />
        </div>
      </div>
    </DashboardContext.Provider>
  );
}