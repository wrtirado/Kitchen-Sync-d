from datetime import date, datetime
from decimal import Decimal
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.meal_plan import MealPlanStatus, MealType
from app.schemas.inventory import Money


class MealPlanInstanceCreate(BaseModel):
    recipe_id: uuid.UUID
    planned_date: date
    meal_type: MealType


class MealPlanIngredientPatch(BaseModel):
    id: uuid.UUID | None = None
    food_item_id: uuid.UUID
    quantity: Money = Field(gt=0)
    unit: str = Field(min_length=1, max_length=32)
    notes: str | None = None
    sort_order: int = Field(ge=0)

    @field_validator("unit")
    @classmethod
    def strip_unit(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("unit is required")
        return stripped


class MealPlanInstanceUpdate(BaseModel):
    planned_date: date | None = None
    meal_type: MealType | None = None
    ingredients: list[MealPlanIngredientPatch] | None = None


class InventoryImpactRead(BaseModel):
    food_item_id: uuid.UUID
    food_item_name: str
    canonical_unit: str
    actual: Money
    allocated: Money
    available: Money
    shortfall: Money


class MealPlanIngredientRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    meal_plan_instance_id: uuid.UUID
    food_item_id: uuid.UUID
    food_item_name: str
    canonical_unit: str
    quantity: Money
    unit: str
    quantity_canonical: Money
    notes: str | None
    sort_order: int
    actual: Money
    allocated: Money
    available: Money
    shortfall: Money


class MealPlanInstanceSummary(BaseModel):
    id: uuid.UUID
    household_id: uuid.UUID
    recipe_id: uuid.UUID
    planned_date: date
    meal_type: MealType
    name_snapshot: str
    status: MealPlanStatus
    cooked_at: datetime | None
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    ingredient_count: int
    impact: list[InventoryImpactRead]
    estimated_cost: Money | None = None
    actual_cost: Money | None = None


class MealPlanInstanceRead(MealPlanInstanceSummary):
    ingredients: list[MealPlanIngredientRead]


class MealPlanDayRead(BaseModel):
    date: date
    meals: dict[MealType, list[MealPlanInstanceSummary]]


class MealPlanWeekBudget(BaseModel):
    weekly_budget: Money | None
    spent: Money
    remaining: Money | None
    remaining_meals: int
    target_per_meal: Money | None
    unpriced_meal_count: int


class MealPlanWeekResponse(BaseModel):
    week_start: date
    week_end: date
    meal_types: list[MealType]
    days: list[MealPlanDayRead]
    inventory_impact: list[InventoryImpactRead]
    budget: MealPlanWeekBudget


class MealPlanDeleteResponse(BaseModel):
    instance: MealPlanInstanceRead | None
    deleted: bool
    mode: Literal["cancelled", "hard_deleted"]
    week: MealPlanWeekResponse | None = None
