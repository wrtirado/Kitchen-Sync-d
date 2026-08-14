import { useQuery } from "@tanstack/react-query";
import { getDashboard } from "../../api/dashboard";
import type { DashboardPeriod } from "../../types/api";
import { useAuth } from "../auth/AuthProvider";

export const dashboardQueryKey = ["dashboard"] as const;

export function useDashboardQuery(period: DashboardPeriod = "current") {
  const { token } = useAuth();
  return useQuery({
    queryKey: [...dashboardQueryKey, period],
    enabled: Boolean(token),
    queryFn: ({ signal }) => getDashboard(token!, period, signal),
  });
}
