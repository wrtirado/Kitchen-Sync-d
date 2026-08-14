import { apiRequest } from "./client";
import type {
  GroceryTrip,
  GroceryTripCreate,
  GroceryTripListResponse,
} from "../types/api";

export function listGroceryTrips(
  token: string,
  signal?: AbortSignal,
): Promise<GroceryTripListResponse> {
  return apiRequest<GroceryTripListResponse>("/grocery-trips", {
    token,
    signal,
  });
}

export function getGroceryTrip(
  token: string,
  id: string,
  signal?: AbortSignal,
): Promise<GroceryTrip> {
  return apiRequest<GroceryTrip>(`/grocery-trips/${id}`, { token, signal });
}

export function createGroceryTrip(
  token: string,
  payload: GroceryTripCreate,
): Promise<GroceryTrip> {
  return apiRequest<GroceryTrip>("/grocery-trips", {
    method: "POST",
    token,
    body: payload,
  });
}
