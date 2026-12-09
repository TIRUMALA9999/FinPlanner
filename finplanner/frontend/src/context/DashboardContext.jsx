import { createContext, useContext } from "react";

const DashboardContext = createContext(null);

export function useDashboard() {
  return useContext(DashboardContext);
}

export default DashboardContext;