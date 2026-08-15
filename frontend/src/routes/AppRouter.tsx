import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "../components/AppShell";
import { ProtectedRoute } from "../components/ProtectedRoute";
import { LoginPage } from "../features/auth/LoginPage";
import { FoodItemDetailPage } from "../features/food-items/FoodItemDetailPage";
import { FoodItemFormPage } from "../features/food-items/FoodItemFormPage";
import { FoodItemListPage } from "../features/food-items/FoodItemListPage";
import { CategoryManagementPage } from "../features/categories/CategoryManagementPage";
import { LocationManagementPage } from "../features/locations/LocationManagementPage";
import { InventoryDetailPage } from "../features/inventory/InventoryDetailPage";
import { InventoryListPage } from "../features/inventory/InventoryListPage";
import { GroceryTripDetailPage } from "../features/grocery-trips/GroceryTripDetailPage";
import { GroceryTripEntryPage } from "../features/grocery-trips/GroceryTripEntryPage";
import { GroceryTripListPage } from "../features/grocery-trips/GroceryTripListPage";
import { MealPlanInstancePage } from "../features/meal-plan/MealPlanInstancePage";
import { MealPlanPage } from "../features/meal-plan/MealPlanPage";
import { CookedMealDetailPage } from "../features/meal-plan/CookedMealDetailPage";
import { CookedMealsPage } from "../features/meal-plan/CookedMealsPage";
import { ShoppingListPage } from "../features/shopping/ShoppingListPage";
import { RecipeDetailPage } from "../features/recipes/RecipeDetailPage";
import { RecipeFormPage } from "../features/recipes/RecipeFormPage";
import { RecipeListPage } from "../features/recipes/RecipeListPage";
import { BudgetPage } from "../features/budget/BudgetPage";
import { DashboardPage } from "../features/dashboard/DashboardPage";
import { HomePage } from "./HomePage";
import { paths } from "./paths";

export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path={paths.login} element={<LoginPage />} />

        <Route element={<ProtectedRoute />}>
          <Route element={<AppShell />}>
            <Route index element={<DashboardPage />} />
            <Route path={paths.catalog} element={<HomePage />} />
            <Route path={paths.foodItems} element={<FoodItemListPage />} />
            <Route
              path={paths.foodItemNew}
              element={<FoodItemFormPage mode="create" />}
            />
            <Route
              path="/food-items/:foodItemId"
              element={<FoodItemDetailPage />}
            />
            <Route
              path="/food-items/:foodItemId/edit"
              element={<FoodItemFormPage mode="edit" />}
            />
            <Route
              path={paths.categories}
              element={<CategoryManagementPage />}
            />
            <Route
              path={paths.locations}
              element={<LocationManagementPage />}
            />
            <Route path={paths.dashboard} element={<Navigate to={paths.home} replace />} />
            <Route
              path={paths.inventory}
              element={<InventoryListPage />}
            />
            <Route
              path="/inventory/:foodItemId"
              element={<InventoryDetailPage />}
            />
            <Route path={paths.recipes} element={<RecipeListPage />} />
            <Route
              path={paths.recipeNew}
              element={<RecipeFormPage mode="create" />}
            />
            <Route
              path="/recipes/:recipeId"
              element={<RecipeDetailPage />}
            />
            <Route
              path="/recipes/:recipeId/edit"
              element={<RecipeFormPage mode="edit" />}
            />
            <Route path={paths.mealPlan} element={<MealPlanPage />} />
            <Route
              path="/meal-plan/:instanceId"
              element={<MealPlanInstancePage />}
            />
            <Route path={paths.cookedMeals} element={<CookedMealsPage />} />
            <Route
              path="/cooked-meals/:instanceId"
              element={<CookedMealDetailPage />}
            />
            <Route path={paths.shopping} element={<ShoppingListPage />} />
            <Route path={paths.budget} element={<BudgetPage />} />
            <Route
              path={paths.groceryTrips}
              element={<GroceryTripListPage />}
            />
            <Route
              path={paths.groceryTripNew}
              element={<GroceryTripEntryPage />}
            />
            <Route
              path="/grocery-trips/:tripId"
              element={<GroceryTripDetailPage />}
            />
          </Route>
        </Route>

        <Route path="*" element={<Navigate to={paths.home} replace />} />
      </Routes>
    </BrowserRouter>
  );
}
