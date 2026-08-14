import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  cancelMealPlanInstance,
  cookMealPlanInstance,
  correctMealPlanInstance,
  createMealPlanInstance,
  getCookedMeal,
  getMealPlanInstance,
  getMealPlanWeek,
  listCookedMeals,
  updateMealPlanInstance,
} from "../../api/meal-plan";
import type {
  CookIngredientIn,
  MealPlanInstanceCreate,
  MealPlanInstanceUpdate,
} from "../../types/api";
import { useAuth } from "../auth/AuthProvider";
import { inventoryQueryKey } from "../inventory/hooks";
import { shoppingListQueryKey } from "../shopping/hooks";
import { dashboardQueryKey } from "../dashboard/hooks";

export const mealPlanQueryKey = ["meal-plan"] as const;

export function useMealPlanWeekQuery(week: string) {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [...mealPlanQueryKey, "week", user?.household_id, week],
    enabled: Boolean(token && user?.household_id && week),
    queryFn: ({ signal }) => getMealPlanWeek(token!, week, signal),
  });
}

export function useMealPlanInstanceQuery(instanceId: string | undefined) {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [...mealPlanQueryKey, "detail", user?.household_id, instanceId],
    enabled: Boolean(token && user?.household_id && instanceId),
    retry: false,
    queryFn: ({ signal }) => getMealPlanInstance(token!, instanceId!, signal),
  });
}

function useInvalidatePlanner() {
  const queryClient = useQueryClient();
  return () => {
    void queryClient.invalidateQueries({ queryKey: mealPlanQueryKey });
    void queryClient.invalidateQueries({ queryKey: inventoryQueryKey });
    void queryClient.invalidateQueries({ queryKey: shoppingListQueryKey });
    void queryClient.invalidateQueries({ queryKey: dashboardQueryKey });
  };
}

export function useCreateMealPlanInstanceMutation() {
  const { token } = useAuth();
  const invalidate = useInvalidatePlanner();
  return useMutation({
    mutationFn: (payload: MealPlanInstanceCreate) =>
      createMealPlanInstance(token!, payload),
    onSuccess: invalidate,
  });
}

export function useUpdateMealPlanInstanceMutation(id: string) {
  const { token } = useAuth();
  const invalidate = useInvalidatePlanner();
  return useMutation({
    mutationFn: (payload: MealPlanInstanceUpdate) =>
      updateMealPlanInstance(token!, id, payload),
    onSuccess: invalidate,
  });
}

export function useCancelMealPlanInstanceMutation() {
  const { token } = useAuth();
  const invalidate = useInvalidatePlanner();
  return useMutation({
    mutationFn: (id: string) => cancelMealPlanInstance(token!, id),
    onSuccess: invalidate,
  });
}

export function useCookedMealsQuery(filters: {
  cookedFrom?: string;
  cookedTo?: string;
} = {}) {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [
      ...mealPlanQueryKey,
      "cooked",
      user?.household_id,
      filters.cookedFrom,
      filters.cookedTo,
    ],
    enabled: Boolean(token && user?.household_id),
    queryFn: ({ signal }) => listCookedMeals(token!, filters, signal),
  });
}

export function useCookedMealQuery(instanceId: string | undefined) {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [...mealPlanQueryKey, "cooked-detail", user?.household_id, instanceId],
    enabled: Boolean(token && user?.household_id && instanceId),
    retry: false,
    queryFn: ({ signal }) => getCookedMeal(token!, instanceId!, signal),
  });
}

export function useCookMealMutation(id: string) {
  const { token } = useAuth();
  const invalidate = useInvalidatePlanner();
  return useMutation({
    mutationFn: (ingredients?: CookIngredientIn[] | null) =>
      cookMealPlanInstance(token!, id, ingredients),
    onSuccess: invalidate,
  });
}

export function useCorrectMealMutation(id: string) {
  const { token } = useAuth();
  const invalidate = useInvalidatePlanner();
  return useMutation({
    mutationFn: (ingredients: CookIngredientIn[]) =>
      correctMealPlanInstance(token!, id, ingredients),
    onSuccess: invalidate,
  });
}
