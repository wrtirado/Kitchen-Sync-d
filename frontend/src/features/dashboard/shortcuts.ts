import { paths } from "../../routes/paths";

export type DashboardShortcut = {
  key: string;
  label: string;
  to: string;
};

export const dashboardShortcuts: DashboardShortcut[] = [
  { key: "add-purchase", label: "Add purchase", to: paths.groceryTripNew },
  { key: "adjust", label: "Adjust", to: paths.inventory },
  { key: "plan-meal", label: "Plan meal", to: paths.mealPlan },
  { key: "budget", label: "Budget", to: paths.budget },
  { key: "edit-planned", label: "Edit planned", to: paths.mealPlan },
  { key: "mark-cooked", label: "Mark cooked", to: paths.mealPlan },
  { key: "record-waste", label: "Record waste", to: paths.inventory },
  { key: "shopping", label: "Open shopping list", to: paths.shopping },
];
