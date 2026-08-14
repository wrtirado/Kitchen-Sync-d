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
  {
    to: paths.groceryTrips,
    title: "Grocery trips",
    description: "Record a store run into FIFO lots in one transaction.",
  },
  {
    to: paths.recipes,
    title: "Recipes",
    description: "Reusable templates. Saving never moves inventory.",
  },
    {
        to: paths.mealPlan,
        title: "Meal plan",
        description: "Clone templates into the week. Planning allocates, never consumes.",
    },
    {
        to: paths.cookedMeals,
        title: "Cooked meals",
        description: "Actual FIFO cost history and auditable corrections.",
    },
  {
    to: paths.shopping,
    title: "Shopping",
    description: "Shortfall-driven list plus manual items. Checkoff is not a purchase.",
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
        Phase 9 dashboard is live: Actual inventory value, cooked cost, waste,
        Estimated planned cost, and Shortfall shopping — all projections of
        domain records.
      </p>
    </section>
  );
}
