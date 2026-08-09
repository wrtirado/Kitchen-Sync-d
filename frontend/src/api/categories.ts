import { apiRequest } from "./client";
import type { FoodCategory } from "../types/api";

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
