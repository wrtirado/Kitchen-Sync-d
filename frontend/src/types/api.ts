export type User = {
  id: string;
  household_id: string;
  email: string;
  active: boolean;
  created_at: string;
};

export type Household = {
  id: string;
  name: string;
  created_at: string;
};

export type LoginRequest = {
  email: string;
  password: string;
};

export type LoginResponse = {
  access_token: string;
  token_type: string;
  user: User;
  household_id: string;
};

export type MeResponse = {
  user: User;
  household_id: string;
  household: Household | null;
};

export type HealthResponse = {
  status: string;
  database: string;
  timestamp: string;
};

export type FieldErrorDetail = {
  field: string;
  message: string;
  code?: string;
};

export type ApiErrorBody = {
  detail?: string | FieldErrorDetail | { msg: string }[];
};

export type FoodCategory = {
  id: string;
  household_id: string;
  name: string;
  sort_order: number;
  active: boolean;
  created_at: string;
  updated_at: string;
};

export type FoodCategoryCreate = {
  name: string;
  sort_order?: number | null;
  active?: boolean;
};

export type FoodCategoryUpdate = {
  name?: string;
  sort_order?: number;
  active?: boolean;
};

export type FoodItem = {
  id: string;
  household_id: string;
  name: string;
  category_id: string;
  canonical_unit: string;
  notes: string | null;
  active: boolean;
  created_at: string;
  updated_at: string;
};

export type FoodItemCreate = {
  name: string;
  category_id: string;
  canonical_unit: string;
  notes?: string | null;
  active?: boolean;
};

export type FoodItemUpdate = {
  name?: string;
  category_id?: string;
  canonical_unit?: string;
  notes?: string | null;
  active?: boolean;
};

export type CanonicalUnitValidation = {
  ok: boolean;
  field: string;
  reason: string | null;
  code: string | null;
  unit: string | null;
  family: string | null;
};

export type UnitCatalog = {
  units: string[];
  by_family: Record<string, string[]>;
};

export type StorageLocation = {
  id: string;
  household_id: string;
  parent_location_id: string | null;
  name: string;
  sort_order: number;
  active: boolean;
  created_at: string;
  updated_at: string;
};

export type StorageLocationTreeNode = StorageLocation & {
  children: StorageLocationTreeNode[];
};

export type StorageLocationCreate = {
  name: string;
  parent_location_id?: string | null;
  sort_order?: number | null;
  active?: boolean;
};

export type StorageLocationUpdate = {
  name?: string;
  parent_location_id?: string | null;
  sort_order?: number;
  active?: boolean;
};
