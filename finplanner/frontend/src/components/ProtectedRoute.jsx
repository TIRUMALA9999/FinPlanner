import { useEffect } from "react";
import { Navigate, Outlet, useNavigate } from "react-router-dom";
import { logout, msUntilExpiry } from "../services/authService";

export default function ProtectedRoute() {
  const navigate = useNavigate();
  const token = localStorage.getItem("token");
  const remaining = msUntilExpiry();

  useEffect(() => {
    if (!token) return;
    if (remaining <= 0) {
      logout();
      navigate("/login", { replace: true });
      return;
    }
    const timer = setTimeout(() => {
      logout();
      navigate("/login", { replace: true });
    }, remaining);
    return () => clearTimeout(timer);
  }, [token, remaining, navigate]);

  if (!token || remaining <= 0) {
    return <Navigate to="/login" replace />;
  }
  return <Outlet />;
}