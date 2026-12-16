import { useEffect, useRef, useState } from "react";
import { Navigate, Outlet, useNavigate } from "react-router-dom";
import { logout, msUntilExpiry, refreshToken } from "../services/authService";

const INACTIVITY_LIMIT_MS = 20 * 60 * 1000; // log out after 20 min idle
const WARNING_BEFORE_MS = 2 * 60 * 1000; // warn 2 min before logout
const REFRESH_WHEN_REMAINING_MS = 20 * 60 * 1000;
const REFRESH_RETRY_MS = 30 * 1000; // retry a failed refresh after 30s
const CHECK_EVERY_MS = 1000;

export default function ProtectedRoute() {
  const navigate = useNavigate();
  const token = localStorage.getItem("token");
  const refreshingRef = useRef(false);
  const lastRefreshAttemptRef = useRef(0);
  const lastWriteRef = useRef(0);
  const [secondsLeft, setSecondsLeft] = useState(null);

  const endSession = () => {
    logout();
    navigate("/login", { replace: true });
  };

  const staySignedIn = async () => {
    localStorage.setItem("lastActivity", String(Date.now()));
    setSecondsLeft(null);
    // Force the next check to retry the refresh straight away.
    lastRefreshAttemptRef.current = 0;
    await refreshToken();
  };

  useEffect(() => {
    if (!localStorage.getItem("token")) return;

    const lastActivity = () =>
      Number(localStorage.getItem("lastActivity")) || Date.now();

    if (Date.now() - lastActivity() >= INACTIVITY_LIMIT_MS) {
      endSession();
      return;
    }
    localStorage.setItem("lastActivity", String(Date.now()));

    const onActivity = () => {
      if (Date.now() - lastActivity() >= INACTIVITY_LIMIT_MS) {
        endSession();
        return;
      }
      setSecondsLeft(null);
      if (Date.now() - lastWriteRef.current > 5000) {
        lastWriteRef.current = Date.now();
        localStorage.setItem("lastActivity", String(Date.now()));
      }
    };

    const checkSession = async () => {
      const idleMs = Date.now() - lastActivity();
      if (idleMs >= INACTIVITY_LIMIT_MS || msUntilExpiry() <= 0) {
        endSession();
        return;
      }
      const remainingMs = INACTIVITY_LIMIT_MS - idleMs;
      setSecondsLeft(
        remainingMs <= WARNING_BEFORE_MS ? Math.ceil(remainingMs / 1000) : null
      );
      if (
        msUntilExpiry() < REFRESH_WHEN_REMAINING_MS &&
        !refreshingRef.current &&
        Date.now() - lastRefreshAttemptRef.current >= REFRESH_RETRY_MS
      ) {
        refreshingRef.current = true;
        lastRefreshAttemptRef.current = Date.now();
        const ok = await refreshToken();
        refreshingRef.current = false;
        // A failed refresh (backend restart, network blip) must not log
        // out an active user while their token is still valid. Keep the
        // session and retry; only an actually expired token ends it.
        if (!ok && msUntilExpiry() <= 0) endSession();
      }
    };

    const events = ["click", "keydown", "mousemove", "scroll", "touchstart"];
    events.forEach((event) =>
      window.addEventListener(event, onActivity, { passive: true })
    );
    window.addEventListener("focus", checkSession);
    document.addEventListener("visibilitychange", checkSession);
    const interval = setInterval(checkSession, CHECK_EVERY_MS);

    return () => {
      events.forEach((event) => window.removeEventListener(event, onActivity));
      window.removeEventListener("focus", checkSession);
      document.removeEventListener("visibilitychange", checkSession);
      clearInterval(interval);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [navigate]);

  if (!token || msUntilExpiry() <= 0) {
    return <Navigate to="/login" replace />;
  }

  const countdown =
    secondsLeft === null
      ? ""
      : `${Math.floor(secondsLeft / 60)}:${String(secondsLeft % 60).padStart(2, "0")}`;

  return (
    <>
      <Outlet />
      {secondsLeft !== null && (
        <div
          style={{
            position: "fixed", inset: 0, zIndex: 1000,
            background: "rgba(0, 0, 0, 0.45)",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}
        >
          <div
            style={{
              background: "#fff", borderRadius: 16, padding: "28px 32px",
              maxWidth: 400, width: "90%", textAlign: "center",
              boxShadow: "0 20px 50px rgba(0, 0, 0, 0.25)",
            }}
          >
            <h3 style={{ margin: "0 0 10px", fontSize: 20 }}>Still there?</h3>
            <p style={{ margin: "0 0 22px", color: "#555", lineHeight: 1.5 }}>
              You've been inactive for a while. For your security, you'll be
              signed out in <strong>{countdown}</strong> unless we detect
              activity.
            </p>
            <div style={{ display: "flex", gap: 12, justifyContent: "center" }}>
              <button
                onClick={staySignedIn}
                style={{
                  background: "#505546", color: "#fff", border: "none",
                  borderRadius: 999, padding: "10px 22px", cursor: "pointer",
                  fontWeight: 600,
                }}
              >
                Stay signed in
              </button>
              <button
                onClick={endSession}
                style={{
                  background: "#fff", color: "#505546",
                  border: "1px solid #c9d2c0", borderRadius: 999,
                  padding: "10px 22px", cursor: "pointer", fontWeight: 600,
                }}
              >
                Log out now
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}