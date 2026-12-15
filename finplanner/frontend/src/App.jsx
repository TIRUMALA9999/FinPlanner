import { BrowserRouter, Routes, Route } from "react-router-dom";
import MainLayout from "./layouts/MainLayout";
import Dashboard from "./pages/Dashboard";
import PlaceholderPage from "./pages/PlaceholderPage";
import Transactions from "./pages/Transactions";
import Login from "./pages/Login";
import ProtectedRoute from "./components/ProtectedRoute";
import Agents from "./pages/Agents";
import KnowledgeBase from "./pages/KnowledgeBase";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<ProtectedRoute />}>
          <Route element={<MainLayout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/transactions" element={<Transactions />} />
            <Route
              path="/invoices"
              element={<PlaceholderPage title="Invoices" />}
            />
            <Route
              path="/reports"
              element={<PlaceholderPage title="Reports" />}
            />
            <Route
              path="/calendar"
              element={<PlaceholderPage title="Calendar" />}
            />
            <Route
              path="/company"
              element={<PlaceholderPage title="Company and users" />}
            />

            <Route
              path="/agents"
              element={<Agents/>}
            />
            <Route path="/knowledge-base" element={<KnowledgeBase />} />
            
            <Route
              path="*"
              element={<PlaceholderPage title="Page not found" />}
            />
          </Route>
        </Route>
      </Routes>
    </BrowserRouter>
  );
}