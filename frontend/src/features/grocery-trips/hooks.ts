import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createGroceryTrip,
  getGroceryTrip,
  listGroceryTrips,
} from "../../api/grocery-trips";
import type { GroceryTripCreate } from "../../types/api";
import { useAuth } from "../auth/AuthProvider";
import { inventoryQueryKey } from "../inventory/hooks";
import { dashboardQueryKey } from "../dashboard/hooks";

export const groceryTripsQueryKey = ["grocery-trips"] as const;

export function useGroceryTripsQuery() {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [...groceryTripsQueryKey, "list", user?.household_id],
    enabled: Boolean(token && user?.household_id),
    queryFn: ({ signal }) => listGroceryTrips(token!, signal),
  });
}

export function useGroceryTripQuery(tripId: string | undefined) {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [...groceryTripsQueryKey, "detail", user?.household_id, tripId],
    enabled: Boolean(token && user?.household_id && tripId),
    retry: false,
    queryFn: ({ signal }) => getGroceryTrip(token!, tripId!, signal),
  });
}

export function useCreateGroceryTripMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: GroceryTripCreate) =>
      createGroceryTrip(token!, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: groceryTripsQueryKey });
      void queryClient.invalidateQueries({ queryKey: inventoryQueryKey });
      void queryClient.invalidateQueries({ queryKey: ["food-items"] });
      void queryClient.invalidateQueries({ queryKey: ["shopping-list"] });
      void queryClient.invalidateQueries({ queryKey: dashboardQueryKey });
    },
  });
}
