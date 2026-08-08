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

export type ApiErrorBody = {
  detail?: string | { msg: string }[];
};
