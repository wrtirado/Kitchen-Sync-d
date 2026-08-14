import { apiRequest } from "./client";
import type {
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
