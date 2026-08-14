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
  {
    to: paths.inventory,
    title: "Inventory",
    description: "Lots, FIFO value, adjustments, and use-soon visibility.",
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
          ? `${household.name} already has starter categories and storage locations. Configure the catalog, then stock inventory.`
          : "Starter categories and locations are ready. Configure the catalog, then stock inventory."}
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
        Phase 3 inventory is live: add lots, adjust/waste with FIFO costing, and
        watch expirations. Grocery trips, recipes, and shopping come later.
      </p>
    </section>
  );
}
