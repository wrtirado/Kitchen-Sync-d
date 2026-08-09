export const paths = {
  login: "/login",
  home: "/",
  foodItems: "/food-items",
  foodItemNew: "/food-items/new",
  foodItemDetail: (id: string) => `/food-items/${id}`,
  foodItemEdit: (id: string) => `/food-items/${id}/edit`,
  categories: "/categories",
  locations: "/locations",
  inventory: "/inventory",
  recipes: "/recipes",
  mealPlan: "/meal-plan",
  shopping: "/shopping",
  groceryTrips: "/grocery-trips",
  dashboard: "/dashboard",
} as const;

export type AppPath = (typeof paths)[keyof typeof paths];

/** Phase 2 catalog surfaces — usable immediately after sign-in. */
export const catalogNavItems = [
  { to: paths.home, label: "Home" },
  { to: paths.foodItems, label: "Food items" },
  { to: paths.categories, label: "Categories" },
  { to: paths.locations, label: "Locations" },
] as const;

/** Later-phase placeholders — not part of catalog setup. */
export const laterNavItems = [
  { to: paths.dashboard, label: "Dashboard" },
  { to: paths.inventory, label: "Inventory" },
  { to: paths.recipes, label: "Recipes" },
  { to: paths.mealPlan, label: "Meal plan" },
  { to: paths.shopping, label: "Shopping" },
  { to: paths.groceryTrips, label: "Grocery trips" },
] as const;

/** @deprecated Prefer catalogNavItems + laterNavItems */
export const shellNavItems = [...catalogNavItems, ...laterNavItems] as const;
