export const paths = {
  login: "/login",
  home: "/",
  inventory: "/inventory",
  recipes: "/recipes",
  mealPlan: "/meal-plan",
  shopping: "/shopping",
  groceryTrips: "/grocery-trips",
  dashboard: "/dashboard",
} as const;

export type AppPath = (typeof paths)[keyof typeof paths];

export const shellNavItems = [
  { to: paths.home, label: "Home" },
  { to: paths.dashboard, label: "Dashboard" },
  { to: paths.inventory, label: "Inventory" },
  { to: paths.recipes, label: "Recipes" },
  { to: paths.mealPlan, label: "Meal plan" },
  { to: paths.shopping, label: "Shopping" },
  { to: paths.groceryTrips, label: "Grocery trips" },
] as const;
