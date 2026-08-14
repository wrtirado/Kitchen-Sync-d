import { Link } from "react-router-dom";
import { dashboardShortcuts } from "./shortcuts";

export function ShortcutStrip() {
  return (
    <nav className="shortcut-strip" aria-label="Common actions">
      {dashboardShortcuts.map((item) => (
        <Link key={item.key} className="shortcut-chip" to={item.to}>
          {item.label}
        </Link>
      ))}
    </nav>
  );
}
