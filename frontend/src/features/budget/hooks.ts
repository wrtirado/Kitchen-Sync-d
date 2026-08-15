import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getHouseholdBudget, updateHouseholdBudget } from "../../api/household";
import type { HouseholdBudgetUpdate } from "../../types/api";
import { useAuth } from "../auth/AuthProvider";
import { mealPlanQueryKey } from "../meal-plan/hooks";

export const budgetQueryKey = ["household-budget"] as const;

export function useHouseholdBudgetQuery() {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [...budgetQueryKey, user?.household_id],
    enabled: Boolean(token && user?.household_id),
    queryFn: ({ signal }) => getHouseholdBudget(token!, signal),
  });
}

export function useUpdateHouseholdBudgetMutation() {
  const { token, user } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: HouseholdBudgetUpdate) =>
      updateHouseholdBudget(token!, payload),
    onSuccess: (household) => {
      queryClient.setQueryData(
        [...budgetQueryKey, user?.household_id],
        household,
      );
      void queryClient.invalidateQueries({ queryKey: mealPlanQueryKey });
    },
  });
}
