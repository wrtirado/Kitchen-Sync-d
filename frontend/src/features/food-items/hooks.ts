import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { listCategories } from "../../api/categories";
import {
  createFoodItem,
  getFoodItem,
  listFoodItems,
  updateFoodItem,
} from "../../api/food-items";
import { fetchUnitCatalog, validateCanonicalUnit } from "../../api/units";
import type { FoodItemCreate, FoodItemUpdate } from "../../types/api";
import { useAuth } from "../auth/AuthProvider";

export function useFoodItemsQuery(includeInactive = true) {
  const { token } = useAuth();
  return useQuery({
    queryKey: ["food-items", { includeInactive }],
    enabled: Boolean(token),
    queryFn: ({ signal }) =>
      listFoodItems(token!, { includeInactive, signal }),
  });
}

export function useFoodItemQuery(id: string | undefined) {
  const { token } = useAuth();
  return useQuery({
    queryKey: ["food-items", id],
    enabled: Boolean(token && id),
    queryFn: ({ signal }) => getFoodItem(token!, id!, signal),
  });
}

export function useCategoriesQuery(includeInactive = false) {
  const { token } = useAuth();
  return useQuery({
    queryKey: ["categories", { includeInactive }],
    enabled: Boolean(token),
    queryFn: ({ signal }) =>
      listCategories(token!, { includeInactive, signal }),
  });
}

export function useUnitCatalogQuery() {
  const { token } = useAuth();
  return useQuery({
    queryKey: ["units", "catalog"],
    enabled: Boolean(token),
    queryFn: ({ signal }) => fetchUnitCatalog(token!, signal),
  });
}

export function useValidateCanonicalUnitMutation() {
  const { token } = useAuth();
  return useMutation({
    mutationFn: (unit: string) => validateCanonicalUnit(token!, unit),
  });
}

export function useCreateFoodItemMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: FoodItemCreate) => createFoodItem(token!, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["food-items"] });
    },
  });
}

export function useUpdateFoodItemMutation(id: string) {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: FoodItemUpdate) =>
      updateFoodItem(token!, id, payload),
    onSuccess: (item) => {
      void queryClient.invalidateQueries({ queryKey: ["food-items"] });
      queryClient.setQueryData(["food-items", id], item);
    },
  });
}
