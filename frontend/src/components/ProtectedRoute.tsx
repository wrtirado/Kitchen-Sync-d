import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../features/auth/AuthProvider";
import { paths } from "../routes/paths";

export function ProtectedRoute() {
  const { isAuthenticated, isHydrating } = useAuth();

  if (isHydrating) {
    return (
      <main className="auth-page">
        <section className="auth-card">
          <p className="lede">Loading your household session…</p>
        </section>
      </main>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to={paths.login} replace />;
  }

  return <Outlet />;
}
