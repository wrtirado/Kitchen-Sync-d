export const paths = {
  login: "/login",
  home: "/",
  catalog: "/catalog",
  foodItems: "/food-items",
  foodItemNew: "/food-items/new",
  foodItemDetail: (id: string) => `/food-items/${id}`,
  foodItemEdit: (id: string) => `/food-items/${id}/edit`,
  categories: "/categories",
  locations: "/locations",
  inventory: "/inventory",
  inventoryDetail: (id: string) => `/inventory/${id}`,
  recipes: "/recipes",
  recipeNew: "/recipes/new",
  recipeDetail: (id: string) => `/recipes/${id}`,
  recipeEdit: (id: string) => `/recipes/${id}/edit`,
  mealPlan: "/meal-plan",
  mealPlanDetail: (id: string) => `/meal-plan/${id}`,
  cookedMeals: "/cooked-meals",
  cookedMealDetail: (id: string) => `/cooked-meals/${id}`,
  shopping: "/shopping",
  groceryTrips: "/grocery-trips",
  groceryTripNew: "/grocery-trips/new",
  groceryTripDetail: (id: string) => `/grocery-trips/${id}`,
  dashboard: "/dashboard",
  budget: "/budget",
} as const;

export type AppPath = (typeof paths)[keyof typeof paths];

/** Phase 2/3 catalog + inventory surfaces. */
export const catalogNavItems = [
  { to: paths.home, label: "Dashboard" },
  { to: paths.catalog, label: "Catalog" },
  { to: paths.foodItems, label: "Food items" },
  { to: paths.categories, label: "Categories" },
  { to: paths.locations, label: "Locations" },
  { to: paths.inventory, label: "Inventory" },
  { to: paths.groceryTrips, label: "Grocery trips" },
  { to: paths.recipes, label: "Recipes" },
  { to: paths.mealPlan, label: "Meal plan" },
  { to: paths.cookedMeals, label: "Cooked" },
  { to: paths.shopping, label: "Shopping" },
  { to: paths.budget, label: "Budget" },
] as const;

/** @deprecated Prefer catalogNavItems */
export const laterNavItems = [] as const;

/** @deprecated Prefer catalogNavItems */
export const shellNavItems = [...catalogNavItems] as const;
