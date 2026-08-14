import { apiRequest } from "./client";
import type { DashboardPeriod, DashboardResponse } from "../types/api";

export function getDashboard(
  token: string,
  period: DashboardPeriod = "current",
  signal?: AbortSignal,
): Promise<DashboardResponse> {
  const params = new URLSearchParams();
  if (period && period !== "current") {
    params.set("period", period);
  }
  const query = params.toString();
  return apiRequest<DashboardResponse>(
    `/dashboard${query ? `?${query}` : ""}`,
    { token, signal },
  );
}
