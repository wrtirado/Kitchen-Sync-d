import { apiRequest } from "./client";
import type {
  StorageLocation,
  StorageLocationCreate,
  StorageLocationTreeNode,
  StorageLocationUpdate,
} from "../types/api";

export function listLocationTree(
  token: string,
  options: { includeInactive?: boolean; signal?: AbortSignal } = {},
): Promise<StorageLocationTreeNode[]> {
  const params = new URLSearchParams();
  if (options.includeInactive) {
    params.set("include_inactive", "true");
  }
  const query = params.toString();
  return apiRequest<StorageLocationTreeNode[]>(
    `/locations${query ? `?${query}` : ""}`,
    { token, signal: options.signal },
  );
}

export function createLocation(
  token: string,
  payload: StorageLocationCreate,
): Promise<StorageLocation> {
  return apiRequest<StorageLocation>("/locations", {
    method: "POST",
    token,
    body: payload,
  });
}

export function updateLocation(
  token: string,
  id: string,
  payload: StorageLocationUpdate,
): Promise<StorageLocation> {
  return apiRequest<StorageLocation>(`/locations/${id}`, {
    method: "PATCH",
    token,
    body: payload,
  });
}

export function deleteLocation(token: string, id: string): Promise<void> {
  return apiRequest<void>(`/locations/${id}`, {
    method: "DELETE",
    token,
  });
}
