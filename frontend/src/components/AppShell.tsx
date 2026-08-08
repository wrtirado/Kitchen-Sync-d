import { NavLink, Outlet } from "react-router-dom";
import { shellNavItems } from "../routes/paths";

export function AppShell() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark">HFI</span>
          <div>
            <p className="brand-kicker">Home Food Inventory</p>
            <h1>Household kitchen</h1>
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
