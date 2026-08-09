import { Link } from "react-router-dom";
import { useAuth } from "../features/auth/AuthProvider";
import { paths } from "./paths";

const setupLinks = [
  {
    to: paths.foodItems,
    title: "Food items",
    description: "Create canonical items with category and inventory unit.",
  },
  {
    to: paths.categories,
    title: "Categories",
    description: "Rename, reorder, or deactivate seeded categories.",
  },
  {
    to: paths.locations,
    title: "Locations",
    description: "Match the seeded storage tree to your house.",
  },
] as const;

export function HomePage() {
  const { user, household } = useAuth();

  return (
    <section className="page catalog-page">
      <p className="brand-kicker">Household catalog</p>
      <h2>Welcome{user ? `, ${user.email.split("@")[0]}` : ""}</h2>
      <p className="lede">
        {household
          ? `${household.name} already has starter categories and storage locations. Configure the catalog — no inventory, shopping, or recipe setup required.`
          : "Starter categories and locations are ready. Configure the catalog without inventory workflows."}
      </p>

      <div className="setup-grid">
        {setupLinks.map((link) => (
          <Link key={link.to} className="setup-card" to={link.to}>
            <h3>{link.title}</h3>
            <p>{link.description}</p>
          </Link>
        ))}
      </div>

      <p className="status">
        Phase 2 is catalog-only. Inventory lots, FIFO, grocery trips, recipes,
        and shopping arrive in later phases.
      </p>
    </section>
  );
}
