import { apiRequest } from "./client";
import type {
  ShoppingListItem,
  ShoppingListItemUpdate,
  ShoppingListManualCreate,
  ShoppingListPrefillTripResponse,
  ShoppingListResponse,
} from "../types/api";

export function getShoppingList(
  token: string,
  signal?: AbortSignal,
): Promise<ShoppingListResponse> {
  return apiRequest<ShoppingListResponse>("/shopping-list", { token, signal });
}

export function getShoppingListPrefillTrip(
  token: string,
  signal?: AbortSignal,
): Promise<ShoppingListPrefillTripResponse> {
  return apiRequest<ShoppingListPrefillTripResponse>(
    "/shopping-list/prefill-trip",
    { token, signal },
  );
}

export function createManualShoppingItem(
  token: string,
  payload: ShoppingListManualCreate,
): Promise<ShoppingListItem> {
  return apiRequest<ShoppingListItem>("/shopping-list/manual-items", {
    method: "POST",
    token,
    body: payload,
  });
}

export function updateShoppingListItem(
  token: string,
  id: string,
  payload: ShoppingListItemUpdate,
): Promise<ShoppingListItem> {
  return apiRequest<ShoppingListItem>(`/shopping-list/items/${id}`, {
    method: "PATCH",
    token,
    body: payload,
  });
}

export function deleteShoppingListItem(
  token: string,
  id: string,
): Promise<void> {
  return apiRequest<void>(`/shopping-list/items/${id}`, {
    method: "DELETE",
    token,
  });
}
