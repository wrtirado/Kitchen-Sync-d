import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createCategory,
  listCategories,
  updateCategory,
} from "../../api/categories";
import type { FoodCategoryCreate, FoodCategoryUpdate } from "../../types/api";
import { useAuth } from "../auth/AuthProvider";

export function useManageCategoriesQuery() {
  const { token } = useAuth();
  return useQuery({
    queryKey: ["categories", { includeInactive: true }],
    enabled: Boolean(token),
    queryFn: ({ signal }) =>
      listCategories(token!, { includeInactive: true, signal }),
  });
}

export function useCreateCategoryMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: FoodCategoryCreate) =>
      createCategory(token!, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["categories"] });
    },
  });
}

export function useUpdateCategoryMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      id,
      payload,
    }: {
      id: string;
      payload: FoodCategoryUpdate;
    }) => updateCategory(token!, id, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["categories"] });
    },
  });
}
