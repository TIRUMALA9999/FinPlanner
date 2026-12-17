/* eslint-disable react-refresh/only-export-components -- context + hook file */
import { createContext, useContext } from "react";

const DashboardContext = createContext(null);

export function useDashboard() {
  return useContext(DashboardContext);
}

export default DashboardContext;