import type { ApiErrorBody, FieldErrorDetail } from "../types/api";

export class ApiError extends Error {
  status: number;
  body: ApiErrorBody | null;

  constructor(status: number, message: string, body: ApiErrorBody | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

function getApiBaseUrl(): string {
  return import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8001";
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  token?: string | null;
  signal?: AbortSignal;
};

function isFieldErrorDetail(value: unknown): value is FieldErrorDetail {
  return (
    typeof value === "object" &&
    value !== null &&
    "field" in value &&
    "message" in value &&
    typeof (value as FieldErrorDetail).field === "string" &&
    typeof (value as FieldErrorDetail).message === "string"
  );
}

function detailMessage(body: ApiErrorBody | null, fallback: string): string {
  if (!body?.detail) return fallback;
  if (typeof body.detail === "string") return body.detail;
  if (isFieldErrorDetail(body.detail)) return body.detail.message;
  if (Array.isArray(body.detail) && body.detail[0]?.msg) {
    return body.detail[0].msg;
  }
  return fallback;
}

export function getFieldError(
  error: unknown,
  field: string,
): string | null {
  if (!(error instanceof ApiError)) return null;
  const detail = error.body?.detail;
  if (isFieldErrorDetail(detail) && detail.field === field) {
    return detail.message;
  }
  return null;
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const { method = "GET", body, token, signal } = options;
  const headers: Record<string, string> = {
    Accept: "application/json",
  };

  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${getApiBaseUrl()}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  const parsed = text ? (JSON.parse(text) as ApiErrorBody & T) : null;

  if (!response.ok) {
    throw new ApiError(
      response.status,
      detailMessage(parsed, `Request failed (${response.status})`),
      parsed,
    );
  }

  return parsed as T;
}

export const apiBaseUrl = getApiBaseUrl();
