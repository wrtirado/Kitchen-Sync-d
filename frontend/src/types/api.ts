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
  weekly_food_budget: string | null;
  created_at: string;
};

export type HouseholdBudgetUpdate = {
  weekly_food_budget: string | null;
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

export type InventoryLocation = {
  id: string;
  name: string;
};

export type InventoryListItem = {
  food_item_id: string;
  name: string;
  category_id: string;
  category_name: string;
  canonical_unit: string;
  actual: string;
  allocated: string;
  available: string;
  shortfall: string;
  value: string;
  locations: InventoryLocation[];
  last_purchase_date: string | null;
};

export type InventoryListResponse = {
  items: InventoryListItem[];
  total_value: string;
};

export type InventoryLot = {
  id: string;
  household_id: string;
  food_item_id: string;
  grocery_trip_id: string | null;
  original_quantity: string;
  remaining_quantity: string;
  canonical_unit: string;
  total_purchase_cost: string;
  unit_cost: string;
  purchase_date: string;
  expiration_date: string | null;
  storage_location_id: string | null;
  store: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
  expiration_status: "expired" | "expiring_soon" | "ok" | "no_expiration" | null;
  days_until_expiration: number | null;
  storage_location: InventoryLocation | null;
};

export type InventoryTransaction = {
  id: string;
  household_id: string;
  food_item_id: string;
  inventory_lot_id: string;
  transaction_type: string;
  quantity_delta: string;
  cost_delta: string;
  source_type: string;
  source_id: string | null;
  reason: string | null;
  created_by: string;
  created_at: string;
};

export type InventoryDetail = {
  food_item_id: string;
  name: string;
  category_id: string;
  category_name: string;
  canonical_unit: string;
  actual: string;
  allocated: string;
  available: string;
  shortfall: string;
  value: string;
  locations: InventoryLocation[];
  last_purchase_date: string | null;
  lots: InventoryLot[];
  recent_transactions: InventoryTransaction[];
};

export type FifoBreakdownRow = {
  lot_id: string;
  quantity_consumed: string;
  cost_consumed: string;
};

export type InventoryAdjustmentCreate = {
  food_item_id: string;
  quantity_delta: string;
  canonical_unit: string;
  reason: string;
  notes?: string | null;
};

export type InventoryAdjustment = {
  food_item_id: string;
  quantity_delta: string;
  canonical_unit: string;
  reason: string;
  notes: string | null;
  fifo_breakdown: FifoBreakdownRow[];
  actual: string;
  value: string;
};

export type WasteReason = "Spoiled" | "Discarded" | "Giveaway" | "Correction";

export type InventoryWasteCreate = {
  food_item_id: string;
  quantity: string;
  canonical_unit: string;
  reason: WasteReason;
  notes?: string | null;
};

export type InventoryWaste = {
  food_item_id: string;
  quantity: string;
  canonical_unit: string;
  reason: WasteReason;
  notes: string | null;
  cost_wasted: string;
  fifo_breakdown: FifoBreakdownRow[];
  actual: string;
  value: string;
};

export type InventoryLotCreate = {
  food_item_id: string;
  original_quantity: string;
  total_purchase_cost: string;
  canonical_unit: string;
  purchase_date: string;
  expiration_date?: string | null;
  storage_location_id?: string | null;
  store?: string | null;
  notes?: string | null;
};

export type ExpiringSoonGroup = {
  food_item_id: string;
  food_item_name: string;
  canonical_unit: string;
  lots: InventoryLot[];
};

export type ExpiringSoonResponse = {
  items: ExpiringSoonGroup[];
};

export type GroceryTripListItem = {
  id: string;
  household_id: string;
  store: string;
  purchase_date: string;
  notes: string | null;
  created_by: string;
  created_at: string;
  line_count: number;
  total_cost: string;
};

export type GroceryTripListResponse = {
  items: GroceryTripListItem[];
};

export type GroceryTrip = GroceryTripListItem & {
  lots: InventoryLot[];
};

export type InlineFoodItemCreate = {
  name: string;
  category_id: string;
  canonical_unit: string;
  notes?: string | null;
};

export type PurchaseLineCreate = {
  food_item_id?: string | null;
  inline_food_item?: InlineFoodItemCreate | null;
  actual_qty?: string | null;
  actual_total_price?: string | null;
  quantity_unit?: string | null;
  storage_location_id?: string | null;
  expiration_date?: string | null;
};

export type GroceryTripCreate = {
  store: string;
  purchase_date: string;
  notes?: string | null;
  purchase_lines: PurchaseLineCreate[];
  prefill_source?: string | null;
};

export type RecipeIngredient = {
  id: string;
  recipe_id: string;
  food_item_id: string;
  food_item_name: string;
  canonical_unit: string;
  quantity: string;
  unit: string;
  notes: string | null;
  sort_order: number;
};

export type RecipeListItem = {
  id: string;
  household_id: string;
  name: string;
  description: string | null;
  active: boolean;
  ingredient_count: number;
  estimated_total_cost: string | null;
  created_at: string;
  updated_at: string;
};

export type RecipeListResponse = {
  items: RecipeListItem[];
};

export type Recipe = {
  id: string;
  household_id: string;
  name: string;
  description: string | null;
  instructions: string | null;
  active: boolean;
  created_at: string;
  updated_at: string;
  ingredients: RecipeIngredient[];
};

export type RecipeIngredientWrite = {
  id?: string | null;
  food_item_id: string;
  quantity: string;
  unit: string;
  notes?: string | null;
  sort_order: number;
};

export type RecipeCreate = {
  name: string;
  description?: string | null;
  instructions?: string | null;
  active?: boolean;
  ingredients: RecipeIngredientWrite[];
};

export type RecipeUpdate = {
  name?: string;
  description?: string | null;
  instructions?: string | null;
  active?: boolean;
  ingredients?: RecipeIngredientWrite[];
};

export type RecipePreviewIngredient = {
  recipe_ingredient_id: string;
  food_item_id: string;
  food_item_name: string;
  quantity: string;
  unit: string;
  required_canonical_qty: string;
  canonical_unit: string;
  actual_qty: string;
  missing: boolean;
  estimated_cost: string | null;
  estimated: boolean;
};

export type RecipePreview = {
  recipe_id: string;
  estimated: boolean;
  estimated_total_cost: string | null;
  priced_ingredient_count: number;
  missing_ingredient_count: number;
  ingredients: RecipePreviewIngredient[];
};

export type MealType = "BREAKFAST" | "LUNCH" | "DINNER" | "SNACK";

export type MealPlanStatus = "PLANNED" | "COOKED" | "CANCELLED";

export type InventoryImpact = {
  food_item_id: string;
  food_item_name: string;
  canonical_unit: string;
  actual: string;
  allocated: string;
  available: string;
  shortfall: string;
};

export type MealPlanIngredient = {
  id: string;
  meal_plan_instance_id: string;
  food_item_id: string;
  food_item_name: string;
  canonical_unit: string;
  quantity: string;
  unit: string;
  quantity_canonical: string;
  notes: string | null;
  sort_order: number;
  actual: string;
  allocated: string;
  available: string;
  shortfall: string;
};

export type MealPlanInstanceSummary = {
  id: string;
  household_id: string;
  recipe_id: string;
  planned_date: string;
  meal_type: MealType;
  name_snapshot: string;
  status: MealPlanStatus;
  cooked_at: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
  ingredient_count: number;
  impact: InventoryImpact[];
  estimated_cost: string | null;
  actual_cost: string | null;
};

export type MealPlanInstance = MealPlanInstanceSummary & {
  ingredients: MealPlanIngredient[];
};

export type MealPlanInstanceCreate = {
  recipe_id: string;
  planned_date: string;
  meal_type: MealType;
};

export type MealPlanIngredientPatch = {
  id?: string | null;
  food_item_id: string;
  quantity: string;
  unit: string;
  notes?: string | null;
  sort_order: number;
};

export type MealPlanInstanceUpdate = {
  planned_date?: string;
  meal_type?: MealType;
  ingredients?: MealPlanIngredientPatch[];
};

export type MealPlanDay = {
  date: string;
  meals: Record<MealType, MealPlanInstanceSummary[]>;
};

export type MealPlanWeekBudget = {
  weekly_budget: string | null;
  spent: string;
  remaining: string | null;
  remaining_meals: number;
  target_per_meal: string | null;
  unpriced_meal_count: number;
};

export type MealPlanWeek = {
  week_start: string;
  week_end: string;
  meal_types: MealType[];
  days: MealPlanDay[];
  inventory_impact: InventoryImpact[];
  budget: MealPlanWeekBudget;
};

export type MealPlanDeleteResponse = {
  instance: MealPlanInstance | null;
  deleted: boolean;
  mode: "cancelled" | "hard_deleted";
  week: MealPlanWeek | null;
};

export type CookIngredientIn = {
  food_item_id: string;
  quantity: string;
  unit: string;
  notes?: string | null;
};

export type CookLotBreakdown = {
  lot_id: string;
  quantity_consumed: string;
  cost_consumed: string;
};

export type CookIssue = {
  food_item_id: string;
  food_item_name: string;
  quantity: string;
  unit: string;
  quantity_canonical: string;
  canonical_unit: string;
  cost: string;
  lots: CookLotBreakdown[];
};

export type IngredientDeficiency = {
  food_item_id: string;
  food_item_name: string;
  requested: string;
  available: string;
  shortfall: string;
  unit: string;
};

export type ShoppingRecalcSummary = {
  recalculated: boolean;
  item_count: number;
};

export type CookMealResponse = {
  instance: MealPlanInstance;
  cooked_at: string;
  total_actual_cost: string;
  issues: CookIssue[];
  shopping: ShoppingRecalcSummary;
  deficiencies: IngredientDeficiency[];
};

export type CorrectMealResponse = {
  instance_id: string;
  correction_id: string | null;
  total_actual_cost: string;
  issues: CookIssue[];
  shopping: ShoppingRecalcSummary;
  inventory_changed: boolean;
  instance: MealPlanInstance | null;
};

export type CookedLotEvent = {
  transaction_id: string;
  food_item_id: string;
  food_item_name: string;
  inventory_lot_id: string;
  transaction_type: string;
  source_type: string;
  source_id: string | null;
  quantity_delta: string;
  cost_delta: string;
  created_at: string;
};

export type CookedMealHistorySummary = {
  id: string;
  name_snapshot: string;
  planned_date: string;
  cooked_at: string | null;
  total_actual_cost: string | null;
  ingredient_count: number;
};

export type CookedMealHistoryDetail = {
  instance: MealPlanInstance;
  total_actual_cost: string | null;
  planned_cost_label: string;
  actual_cost_label: string;
  lot_events: CookedLotEvent[];
  actual_quantities: Record<string, string>;
};

export type CookedMealHistoryListResponse = {
  items: CookedMealHistorySummary[];
};

export type ShoppingListSourceType = "MEAL_PLAN_DERIVED" | "MANUAL";

export type ShoppingListItem = {
  id: string;
  household_id: string;
  food_item_id: string;
  food_item_name: string;
  source_type: ShoppingListSourceType;
  required_quantity: string;
  unit: string;
  manual_quantity: string | null;
  checked: boolean;
  notes: string | null;
  created_at: string;
  updated_at: string;
};

export type ShoppingListResponse = {
  items: ShoppingListItem[];
};

export type ShoppingListManualCreate = {
  food_item_id: string;
  required_quantity: string;
  unit: string;
  manual_quantity?: string | null;
  notes?: string | null;
};

export type ShoppingListItemUpdate = {
  required_quantity?: string;
  unit?: string;
  manual_quantity?: string | null;
  notes?: string | null;
  checked?: boolean;
};

export type ShoppingListPrefillTripItem = {
  food_item_id: string;
  food_item_name: string;
  planned_qty: string;
  unit: string;
  checked: boolean;
  notes: string | null;
};

export type ShoppingListPrefillTripResponse = {
  items: ShoppingListPrefillTripItem[];
};

export type DashboardPeriod = "current" | "last_month" | "last_week";

export type MetricLabel =
  | "Actual"
  | "Allocated"
  | "Available"
  | "Shortfall"
  | "Estimated"
  | "On Shopping List";

export type MoneyMetric = {
  key: string;
  name: string;
  value: string;
  unit: "USD";
  label: MetricLabel;
  period_scope: "current" | "month" | "week";
  help_text: string | null;
};

export type CountMetric = {
  key: string;
  name: string;
  value: number;
  unit: "count";
  label: MetricLabel;
  period_scope: "current" | "month" | "week";
  help_text: string | null;
};

export type PlannedMealCostMetric = MoneyMetric & {
  breakdown: {
    stocked_cost: string;
    stocked_label: MetricLabel;
    unresolved_shortfall_qty: string;
    unresolved_shortfall_label: MetricLabel;
  };
};

export type ShoppingRequiredLine = {
  food_item_id: string;
  food_item_name: string;
  quantity: string;
  unit: string;
  estimated_cash: string | null;
  label: MetricLabel;
  cash_label: MetricLabel | null;
};

export type ShoppingRequiredMetric = {
  key: string;
  name: string;
  quantity: string;
  quantity_label: MetricLabel;
  estimated_cash: string | null;
  cash_label: MetricLabel | null;
  unit: "mixed";
  period_scope: "current" | "month" | "week";
  help_text: string | null;
  lines: ShoppingRequiredLine[];
};

export type ExpiringSoonLotMetric = {
  lot_id: string;
  food_item_id: string;
  food_item_name: string;
  remaining_quantity: string;
  canonical_unit: string;
  expiration_date: string | null;
  days_until_expiration: number | null;
  expiration_status: string;
};

export type ExpiringSoonMetric = CountMetric & {
  lots: ExpiringSoonLotMetric[];
};

export type DashboardResponse = {
  period: {
    requested: DashboardPeriod;
    month_start: string;
    month_end: string;
    week_start: string;
    week_end: string;
  };
  inventory_value: MoneyMetric;
  purchases: MoneyMetric;
  consumed: MoneyMetric;
  waste: MoneyMetric;
  planned_meal_cost: PlannedMealCostMetric;
  additional_shopping: ShoppingRequiredMetric;
  planned_meals: CountMetric;
  expiring_soon: ExpiringSoonMetric;
};


