import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createInventoryLot,
  getInventoryDetail,
  listExpiringSoon,
  listInventory,
  postInventoryAdjustment,
  postInventoryWaste,
} from "../../api/inventory";
import type {
  InventoryAdjustmentCreate,
  InventoryLotCreate,
  InventoryWasteCreate,
} from "../../types/api";
import { useAuth } from "../auth/AuthProvider";

export const inventoryQueryKey = ["inventory"] as const;

export function useInventoryQuery(options: {
  sort?: string;
  storageLocationId?: string;
} = {}) {
  const { token } = useAuth();
  return useQuery({
    queryKey: [...inventoryQueryKey, "list", options],
    enabled: Boolean(token),
    queryFn: ({ signal }) =>
      listInventory(token!, {
        sort: options.sort,
        storageLocationId: options.storageLocationId,
        signal,
      }),
  });
}

export function useInventoryDetailQuery(foodItemId: string | undefined) {
  const { token } = useAuth();
  return useQuery({
    queryKey: [...inventoryQueryKey, "detail", foodItemId],
    enabled: Boolean(token && foodItemId),
    queryFn: ({ signal }) => getInventoryDetail(token!, foodItemId!, signal),
  });
}

export function useExpiringSoonQuery() {
  const { token } = useAuth();
  return useQuery({
    queryKey: [...inventoryQueryKey, "expiring-soon"],
    enabled: Boolean(token),
    queryFn: ({ signal }) => listExpiringSoon(token!, signal),
  });
}

function invalidateInventory(queryClient: ReturnType<typeof useQueryClient>) {
  void queryClient.invalidateQueries({ queryKey: inventoryQueryKey });
  void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
}

export function usePostAdjustmentMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: InventoryAdjustmentCreate) =>
      postInventoryAdjustment(token!, payload),
    onSuccess: () => invalidateInventory(queryClient),
  });
}

export function usePostWasteMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: InventoryWasteCreate) =>
      postInventoryWaste(token!, payload),
    onSuccess: () => invalidateInventory(queryClient),
  });
}

export function useCreateLotMutation() {
  const { token } = useAuth();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: InventoryLotCreate) =>
      createInventoryLot(token!, payload),
    onSuccess: () => invalidateInventory(queryClient),
  });
}
