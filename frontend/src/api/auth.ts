import { apiRequest } from "./client";
import type {
  HealthResponse,
  LoginRequest,
  LoginResponse,
  MeResponse,
} from "../types/api";

export function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return apiRequest<HealthResponse>("/health", { signal });
}

export function loginRequest(payload: LoginRequest): Promise<LoginResponse> {
  return apiRequest<LoginResponse>("/auth/login", {
    method: "POST",
    body: payload,
  });
}

export function fetchMe(token: string, signal?: AbortSignal): Promise<MeResponse> {
  return apiRequest<MeResponse>("/auth/me", { token, signal });
}

export function logoutRequest(token: string | null): Promise<{ detail: string }> {
  return apiRequest<{ detail: string }>("/auth/logout", {
    method: "POST",
    token,
  });
}
