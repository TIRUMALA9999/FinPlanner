import {
  BrowserRouter,
  Navigate,
  Routes,
  Route,
} from "react-router-dom";
import MainLayout from "./layouts/MainLayout";
import Dashboard from "./pages/Dashboard";
import PlaceholderPage from "./pages/PlaceholderPage";
import Transactions from "./pages/Transactions";
import Login from "./pages/Login";
import Register from "./pages/Register";
import ProtectedRoute from "./components/ProtectedRoute";
import Chatbot from "./pages/Chatbot";
import Agent from "./pages/Agent";
import KnowledgeBase from "./pages/KnowledgeBase";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route element={<ProtectedRoute />}>
          <Route element={<MainLayout />}>
            <Route path="/" element={<Dashboard />} />
            <Route
              path="/transactions"
              element={<Transactions />}
            />
            <Route path="/chatbot" element={<Chatbot />} />
            <Route path="/ai-agent" element={<Agent />} />
            <Route
              path="/agents"
              element={<Navigate to="/chatbot" replace />}
            />
            <Route
              path="/knowledge-base"
              element={<KnowledgeBase />}
            />
            <Route
              path="*"
              element={
                <PlaceholderPage title="Page not found" />
              }
            />
          </Route>
        </Route>
      </Routes>
    </BrowserRouter>
  );
}