import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  cancelMealPlanInstance,
  createMealPlanInstance,
  getMealPlanInstance,
  getMealPlanWeek,
  updateMealPlanInstance,
} from "../../api/meal-plan";
import type {
  MealPlanInstanceCreate,
  MealPlanInstanceUpdate,
} from "../../types/api";
import { useAuth } from "../auth/AuthProvider";
import { inventoryQueryKey } from "../inventory/hooks";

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
