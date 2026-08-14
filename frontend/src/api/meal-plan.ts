import { apiRequest } from "./client";
import type {
  CookedMealHistoryDetail,
  CookedMealHistoryListResponse,
  CookMealResponse,
  CorrectMealResponse,
  CookIngredientIn,
  MealPlanDeleteResponse,
  MealPlanInstance,
  MealPlanInstanceCreate,
  MealPlanInstanceUpdate,
  MealPlanWeek,
} from "../types/api";

export function getMealPlanWeek(
  token: string,
  week: string,
  signal?: AbortSignal,
): Promise<MealPlanWeek> {
  const params = new URLSearchParams({ week });
  return apiRequest<MealPlanWeek>(`/meal-plan?${params.toString()}`, {
    token,
    signal,
  });
}

export function getMealPlanInstance(
  token: string,
  id: string,
  signal?: AbortSignal,
): Promise<MealPlanInstance> {
  return apiRequest<MealPlanInstance>(`/meal-plan/instances/${id}`, {
    token,
    signal,
  });
}

export function createMealPlanInstance(
  token: string,
  payload: MealPlanInstanceCreate,
): Promise<MealPlanInstance> {
  return apiRequest<MealPlanInstance>("/meal-plan/instances", {
    method: "POST",
    token,
    body: payload,
  });
}

export function updateMealPlanInstance(
  token: string,
  id: string,
  payload: MealPlanInstanceUpdate,
): Promise<MealPlanInstance> {
  return apiRequest<MealPlanInstance>(`/meal-plan/instances/${id}`, {
    method: "PATCH",
    token,
    body: payload,
  });
}

export function cancelMealPlanInstance(
  token: string,
  id: string,
  options: { hard?: boolean } = {},
): Promise<MealPlanDeleteResponse> {
  const params = new URLSearchParams();
  if (options.hard) params.set("hard", "true");
  const query = params.toString();
  return apiRequest<MealPlanDeleteResponse>(
    `/meal-plan/instances/${id}${query ? `?${query}` : ""}`,
    { method: "DELETE", token },
  );
}

export function cookMealPlanInstance(
  token: string,
  id: string,
  ingredients?: CookIngredientIn[] | null,
): Promise<CookMealResponse> {
  return apiRequest<CookMealResponse>(`/meal-plan/instances/${id}/cook`, {
    method: "POST",
    token,
    body: { ingredients: ingredients ?? null },
  });
}

export function correctMealPlanInstance(
  token: string,
  id: string,
  ingredients: CookIngredientIn[],
): Promise<CorrectMealResponse> {
  return apiRequest<CorrectMealResponse>(`/meal-plan/instances/${id}/correct`, {
    method: "POST",
    token,
    body: { ingredients },
  });
}

export function listCookedMeals(
  token: string,
  filters: { cookedFrom?: string; cookedTo?: string } = {},
  signal?: AbortSignal,
): Promise<CookedMealHistoryListResponse> {
  const params = new URLSearchParams();
  if (filters.cookedFrom) params.set("cooked_from", filters.cookedFrom);
  if (filters.cookedTo) params.set("cooked_to", filters.cookedTo);
  const query = params.toString();
  return apiRequest<CookedMealHistoryListResponse>(
    `/meal-plan/cooked${query ? `?${query}` : ""}`,
    { token, signal },
  );
}

export function getCookedMeal(
  token: string,
  id: string,
  signal?: AbortSignal,
): Promise<CookedMealHistoryDetail> {
  return apiRequest<CookedMealHistoryDetail>(`/meal-plan/cooked/${id}`, {
    token,
    signal,
  });
}
