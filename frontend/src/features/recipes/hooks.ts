import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createRecipe,
  deactivateRecipe,
  getRecipe,
  getRecipePreview,
  listRecipes,
  updateRecipe,
} from "../../api/recipes";
import type { RecipeCreate, RecipeUpdate } from "../../types/api";
import { useAuth } from "../auth/AuthProvider";

export const recipesQueryKey = ["recipes"] as const;

export function useRecipesQuery(includeInactive = false) {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [...recipesQueryKey, "list", user?.household_id, { includeInactive }],
    enabled: Boolean(token && user?.household_id),
    queryFn: ({ signal }) =>
      listRecipes(token!, { includeInactive, signal }),
  });
}

export function useRecipeQuery(recipeId: string | undefined) {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [...recipesQueryKey, "detail", user?.household_id, recipeId],
    enabled: Boolean(token && user?.household_id && recipeId),
    retry: false,
    queryFn: ({ signal }) => getRecipe(token!, recipeId!, signal),
  });
}

export function useRecipePreviewQuery(recipeId: string | undefined) {
  const { token, user } = useAuth();
  return useQuery({
    queryKey: [...recipesQueryKey, "preview", user?.household_id, recipeId],
    enabled: Boolean(token && user?.household_id && recipeId),
    retry: false,
    queryFn: ({ signal }) => getRecipePreview(token!, recipeId!, signal),
  });
}

export function useCreateRecipeMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: RecipeCreate) => createRecipe(token!, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: recipesQueryKey });
    },
  });
}

export function useUpdateRecipeMutation(id: string) {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: RecipeUpdate) => updateRecipe(token!, id, payload),
    onSuccess: (recipe) => {
      void queryClient.invalidateQueries({ queryKey: recipesQueryKey });
      queryClient.setQueryData(
        [...recipesQueryKey, "detail", recipe.household_id, id],
        recipe,
      );
    },
  });
}

export function useDeactivateRecipeMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => deactivateRecipe(token!, id),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: recipesQueryKey });
    },
  });
}
