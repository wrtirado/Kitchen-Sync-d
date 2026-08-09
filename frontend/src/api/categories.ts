import { apiRequest } from "./client";
import type {
  FoodCategory,
  FoodCategoryCreate,
  FoodCategoryUpdate,
} from "../types/api";

export function listCategories(
  token: string,
  options: { includeInactive?: boolean; signal?: AbortSignal } = {},
): Promise<FoodCategory[]> {
  const params = new URLSearchParams();
  if (options.includeInactive) {
    params.set("include_inactive", "true");
  }
  const query = params.toString();
  return apiRequest<FoodCategory[]>(
    `/categories${query ? `?${query}` : ""}`,
    { token, signal: options.signal },
  );
}

export function createCategory(
  token: string,
  payload: FoodCategoryCreate,
): Promise<FoodCategory> {
  return apiRequest<FoodCategory>("/categories", {
    method: "POST",
    token,
    body: payload,
  });
}

export function updateCategory(
  token: string,
  id: string,
  payload: FoodCategoryUpdate,
): Promise<FoodCategory> {
  return apiRequest<FoodCategory>(`/categories/${id}`, {
    method: "PATCH",
    token,
    body: payload,
  });
}
