from datetime import date, datetime
from decimal import Decimal
import uuid

from pydantic import BaseModel, Field, field_validator

from app.schemas.inventory import Money
from app.schemas.meal_plan import MealPlanInstanceRead


class CookIngredientIn(BaseModel):
    food_item_id: uuid.UUID
    quantity: Money = Field(gt=0)
    unit: str = Field(min_length=1, max_length=32)
    notes: str | None = None

    @field_validator("unit")
    @classmethod
    def strip_unit(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("unit is required")
        return stripped


class CookMealRequest(BaseModel):
    ingredients: list[CookIngredientIn] | None = None


class CookLotBreakdownRead(BaseModel):
    lot_id: uuid.UUID
    quantity_consumed: Money
    cost_consumed: Money


class CookIssueRead(BaseModel):
    food_item_id: uuid.UUID
    food_item_name: str
    quantity: Money
    unit: str
    quantity_canonical: Money
    canonical_unit: str
    cost: Money
    lots: list[CookLotBreakdownRead]


class IngredientDeficiencyRead(BaseModel):
    food_item_id: uuid.UUID
    food_item_name: str
    requested: Money
    available: Money
    shortfall: Money
    unit: str


class ShoppingRecalcSummary(BaseModel):
    recalculated: bool
    item_count: int = 0


class CookMealResponse(BaseModel):
    instance: MealPlanInstanceRead
    cooked_at: datetime
    total_actual_cost: Money
    issues: list[CookIssueRead]
    shopping: ShoppingRecalcSummary
    deficiencies: list[IngredientDeficiencyRead] = Field(default_factory=list)


class CorrectMealRequest(BaseModel):
    ingredients: list[CookIngredientIn]


class CorrectMealResponse(BaseModel):
    instance_id: uuid.UUID
    correction_id: uuid.UUID | None
    total_actual_cost: Money
    issues: list[CookIssueRead]
    shopping: ShoppingRecalcSummary
    inventory_changed: bool
    instance: MealPlanInstanceRead | None = None


class CookedLotEventRead(BaseModel):
    transaction_id: uuid.UUID
    food_item_id: uuid.UUID
    food_item_name: str
    inventory_lot_id: uuid.UUID
    transaction_type: str
    source_type: str
    source_id: uuid.UUID | None
    quantity_delta: Money
    cost_delta: Money
    created_at: datetime


class CookedMealHistorySummary(BaseModel):
    id: uuid.UUID
    name_snapshot: str
    planned_date: date
    cooked_at: datetime | None
    total_actual_cost: Money | None
    ingredient_count: int


class CookedMealHistoryDetail(BaseModel):
    instance: MealPlanInstanceRead
    total_actual_cost: Money | None
    planned_cost_label: str = "estimated"
    actual_cost_label: str = "actual"
    lot_events: list[CookedLotEventRead]
    actual_quantities: dict[str, Money]


class CookedMealHistoryListResponse(BaseModel):
    items: list[CookedMealHistorySummary]
