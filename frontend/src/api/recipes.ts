import { apiRequest } from "./client";
import type {
  Recipe,
  RecipeCreate,
  RecipeListResponse,
  RecipePreview,
  RecipeUpdate,
} from "../types/api";

export function listRecipes(
  token: string,
  options: { includeInactive?: boolean; signal?: AbortSignal } = {},
): Promise<RecipeListResponse> {
  const params = new URLSearchParams();
  if (options.includeInactive) {
    params.set("include_inactive", "true");
  }
  const query = params.toString();
  return apiRequest<RecipeListResponse>(
    `/recipes${query ? `?${query}` : ""}`,
    { token, signal: options.signal },
  );
}

export function getRecipe(
  token: string,
  id: string,
  signal?: AbortSignal,
): Promise<Recipe> {
  return apiRequest<Recipe>(`/recipes/${id}`, { token, signal });
}

export function getRecipePreview(
  token: string,
  id: string,
  signal?: AbortSignal,
): Promise<RecipePreview> {
  return apiRequest<RecipePreview>(`/recipes/${id}/preview`, { token, signal });
}

export function createRecipe(
  token: string,
  payload: RecipeCreate,
): Promise<Recipe> {
  return apiRequest<Recipe>("/recipes", {
    method: "POST",
    token,
    body: payload,
  });
}

export function updateRecipe(
  token: string,
  id: string,
  payload: RecipeUpdate,
): Promise<Recipe> {
  return apiRequest<Recipe>(`/recipes/${id}`, {
    method: "PATCH",
    token,
    body: payload,
  });
}

export function deactivateRecipe(token: string, id: string): Promise<Recipe> {
  return apiRequest<Recipe>(`/recipes/${id}`, {
    method: "DELETE",
    token,
  });
}
