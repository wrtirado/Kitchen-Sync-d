import { Navigate, Outlet } from "react-router-dom";
import { isAuthenticated } from "../utils/auth-storage";
import { paths } from "../routes/paths";

export function ProtectedRoute() {
  if (!isAuthenticated()) {
    return <Navigate to={paths.login} replace />;
  }

  return <Outlet />;
}
