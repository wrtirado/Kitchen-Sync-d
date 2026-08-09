import { apiRequest } from "./client";
import type {
  FoodItem,
  FoodItemCreate,
  FoodItemUpdate,
} from "../types/api";

export function listFoodItems(
  token: string,
  options: { includeInactive?: boolean; signal?: AbortSignal } = {},
): Promise<FoodItem[]> {
  const params = new URLSearchParams();
  if (options.includeInactive) {
    params.set("include_inactive", "true");
  }
  const query = params.toString();
  return apiRequest<FoodItem[]>(
    `/food-items${query ? `?${query}` : ""}`,
    { token, signal: options.signal },
  );
}

export function getFoodItem(
  token: string,
  id: string,
  signal?: AbortSignal,
): Promise<FoodItem> {
  return apiRequest<FoodItem>(`/food-items/${id}`, { token, signal });
}

export function createFoodItem(
  token: string,
  payload: FoodItemCreate,
): Promise<FoodItem> {
  return apiRequest<FoodItem>("/food-items", {
    method: "POST",
    token,
    body: payload,
  });
}

export function updateFoodItem(
  token: string,
  id: string,
  payload: FoodItemUpdate,
): Promise<FoodItem> {
  return apiRequest<FoodItem>(`/food-items/${id}`, {
    method: "PATCH",
    token,
    body: payload,
  });
}
