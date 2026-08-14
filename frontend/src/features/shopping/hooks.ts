import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createManualShoppingItem,
  deleteShoppingListItem,
  getShoppingList,
  getShoppingListPrefillTrip,
  updateShoppingListItem,
} from "../../api/shopping-list";
import type {
  ShoppingListItemUpdate,
  ShoppingListManualCreate,
} from "../../types/api";
import { useAuth } from "../auth/AuthProvider";
import { dashboardQueryKey } from "../dashboard/hooks";

export const shoppingListQueryKey = ["shopping-list"] as const;

export function useShoppingListQuery() {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [...shoppingListQueryKey, "list", user?.household_id],
    enabled: Boolean(token && user?.household_id),
    queryFn: ({ signal }) => getShoppingList(token!, signal),
  });
}

export function useShoppingPrefillTripQuery(enabled: boolean) {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [...shoppingListQueryKey, "prefill", user?.household_id],
    enabled: Boolean(enabled && token && user?.household_id),
    queryFn: ({ signal }) => getShoppingListPrefillTrip(token!, signal),
  });
}

export function useCreateManualShoppingItemMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ShoppingListManualCreate) =>
      createManualShoppingItem(token!, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: shoppingListQueryKey });
      void queryClient.invalidateQueries({ queryKey: dashboardQueryKey });
    },
  });
}

export function useUpdateShoppingListItemMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      id,
      payload,
    }: {
      id: string;
      payload: ShoppingListItemUpdate;
    }) => updateShoppingListItem(token!, id, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: shoppingListQueryKey });
      void queryClient.invalidateQueries({ queryKey: dashboardQueryKey });
    },
  });
}

export function useDeleteShoppingListItemMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => deleteShoppingListItem(token!, id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: shoppingListQueryKey });
      void queryClient.invalidateQueries({ queryKey: dashboardQueryKey });
    },
  });
}
