import { apiRequest } from "./client";
import type {
  ExpiringSoonResponse,
  InventoryAdjustment,
  InventoryAdjustmentCreate,
  InventoryDetail,
  InventoryListResponse,
  InventoryLot,
  InventoryLotCreate,
  InventoryWaste,
  InventoryWasteCreate,
} from "../types/api";

export function listInventory(
  token: string,
  options: {
    sort?: string;
    storageLocationId?: string;
    signal?: AbortSignal;
  } = {},
): Promise<InventoryListResponse> {
  const params = new URLSearchParams();
  if (options.sort) params.set("sort", options.sort);
  if (options.storageLocationId) {
    params.set("storage_location_id", options.storageLocationId);
  }
  const query = params.toString();
  return apiRequest<InventoryListResponse>(
    `/inventory${query ? `?${query}` : ""}`,
    { token, signal: options.signal },
  );
}

export function getInventoryDetail(
  token: string,
  foodItemId: string,
  signal?: AbortSignal,
): Promise<InventoryDetail> {
  return apiRequest<InventoryDetail>(`/inventory/${foodItemId}`, {
    token,
    signal,
  });
}

export function listExpiringSoon(
  token: string,
  signal?: AbortSignal,
): Promise<ExpiringSoonResponse> {
  return apiRequest<ExpiringSoonResponse>("/inventory/expiring-soon", {
    token,
    signal,
  });
}

export function postInventoryAdjustment(
  token: string,
  payload: InventoryAdjustmentCreate,
): Promise<InventoryAdjustment> {
  return apiRequest<InventoryAdjustment>("/inventory/adjustments", {
    method: "POST",
    token,
    body: payload,
  });
}

export function postInventoryWaste(
  token: string,
  payload: InventoryWasteCreate,
): Promise<InventoryWaste> {
  return apiRequest<InventoryWaste>("/inventory/waste", {
    method: "POST",
    token,
    body: payload,
  });
}

export function createInventoryLot(
  token: string,
  payload: InventoryLotCreate,
): Promise<InventoryLot> {
  return apiRequest<InventoryLot>("/inventory/lots", {
    method: "POST",
    token,
    body: payload,
  });
}
