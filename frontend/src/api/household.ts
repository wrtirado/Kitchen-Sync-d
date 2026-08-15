import { apiRequest } from "./client";
import type { Household, HouseholdBudgetUpdate } from "../types/api";

export function getHouseholdBudget(
  token: string,
  signal?: AbortSignal,
): Promise<Household> {
  return apiRequest<Household>("/household/budget", { token, signal });
}

export function updateHouseholdBudget(
  token: string,
  payload: HouseholdBudgetUpdate,
): Promise<Household> {
  return apiRequest<Household>("/household/budget", {
    method: "PATCH",
    token,
    body: payload,
  });
}
