import { useEffect, useId, useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../features/auth/AuthProvider";
import { useLogoutAction } from "../features/auth/hooks";
import { catalogNavItems, laterNavItems } from "../routes/paths";

export function AppShell() {
  const { user, household } = useAuth();
  const logout = useLogoutAction();
  const [navOpen, setNavOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const navId = useId();

  useEffect(() => {
    function onResize() {
      if (window.innerWidth > 800) {
        setNavOpen(false);
      }
    }
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  async function onSignOut() {
    setSigningOut(true);
    try {
      await logout();
    } finally {
      setSigningOut(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand-row">
          <div className="brand">
            <span className="brand-mark">KS</span>
            <div>
              <p className="brand-kicker">Kitchen Sync'd</p>
              <h1>{household?.name ?? "Household kitchen"}</h1>
            </div>
          </div>

          <div className="header-actions">
            <button
              type="button"
              className="ghost-button nav-toggle"
              aria-expanded={navOpen}
              aria-controls={navId}
              onClick={() => setNavOpen((open) => !open)}
            >
              {navOpen ? "Close menu" : "Menu"}
            </button>

            <div className="session-chip">
              <div>
                <p className="brand-kicker">Signed in</p>
                <p className="session-email">{user?.email ?? "…"}</p>
              </div>
              <button
                type="button"
                className="ghost-button"
                onClick={() => void onSignOut()}
                disabled={signingOut}
              >
                {signingOut ? "Signing out…" : "Sign out"}
              </button>
            </div>
          </div>
        </div>
      </header>

      <div className="app-body">
        <nav
          id={navId}
          className={navOpen ? "app-nav open" : "app-nav"}
          aria-label="Primary"
        >
          {catalogNavItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                isActive ? "nav-link active" : "nav-link"
              }
              end={item.to === "/"}
              onClick={() => setNavOpen(false)}
            >
              {item.label}
            </NavLink>
          ))}
          <p className="nav-section-label">Later phases</p>
          {laterNavItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                isActive
                  ? "nav-link nav-link-muted active"
                  : "nav-link nav-link-muted"
              }
              onClick={() => setNavOpen(false)}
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
