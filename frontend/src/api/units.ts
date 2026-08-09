import { apiRequest } from "./client";
import type { CanonicalUnitValidation, UnitCatalog } from "../types/api";

export function fetchUnitCatalog(
  token: string,
  signal?: AbortSignal,
): Promise<UnitCatalog> {
  return apiRequest<UnitCatalog>("/units", { token, signal });
}

export function validateCanonicalUnit(
  token: string,
  unit: string,
): Promise<CanonicalUnitValidation> {
  return apiRequest<CanonicalUnitValidation>("/units/validate-canonical", {
    method: "POST",
    token,
    body: { unit },
  });
}
