import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../features/auth/AuthProvider";
import { useLogoutAction } from "../features/auth/hooks";
import { shellNavItems } from "../routes/paths";

export function AppShell() {
  const { user, household } = useAuth();
  const logout = useLogoutAction();

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand-row">
          <div className="brand">
            <span className="brand-mark">HFI</span>
            <div>
              <p className="brand-kicker">Home Food Inventory</p>
              <h1>{household?.name ?? "Household kitchen"}</h1>
            </div>
          </div>
          <div className="session-chip">
            <div>
              <p className="brand-kicker">Signed in</p>
              <p className="session-email">{user?.email ?? "…"}</p>
            </div>
            <button type="button" className="ghost-button" onClick={() => void logout()}>
              Sign out
            </button>
          </div>
        </div>
      </header>

      <div className="app-body">
        <nav className="app-nav" aria-label="Primary">
          {shellNavItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                isActive ? "nav-link active" : "nav-link"
              }
              end={item.to === "/"}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <main className="app-main">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
