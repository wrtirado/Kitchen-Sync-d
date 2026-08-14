from datetime import date
from enum import StrEnum
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.inventory import Money


class DashboardPeriod(StrEnum):
    CURRENT = "current"
    LAST_MONTH = "last_month"
    LAST_WEEK = "last_week"


class MetricLabel(StrEnum):
    ACTUAL = "Actual"
    ALLOCATED = "Allocated"
    AVAILABLE = "Available"
    SHORTFALL = "Shortfall"
    ESTIMATED = "Estimated"
    ON_SHOPPING_LIST = "On Shopping List"


PeriodScope = Literal["current", "month", "week"]


class DashboardPeriodMeta(BaseModel):
    requested: DashboardPeriod
    month_start: date
    month_end: date
    week_start: date
    week_end: date


class MoneyMetric(BaseModel):
    key: str
    name: str
    value: Money
    unit: Literal["USD"] = "USD"
    label: MetricLabel
    period_scope: PeriodScope
    help_text: str | None = None


class CountMetric(BaseModel):
    key: str
    name: str
    value: int
    unit: Literal["count"] = "count"
    label: MetricLabel
    period_scope: PeriodScope
    help_text: str | None = None


class PlannedMealCostBreakdown(BaseModel):
    stocked_cost: Money
    stocked_label: MetricLabel = MetricLabel.ESTIMATED
    unresolved_shortfall_qty: Money
    unresolved_shortfall_label: MetricLabel = MetricLabel.SHORTFALL


class PlannedMealCostMetric(MoneyMetric):
    breakdown: PlannedMealCostBreakdown


class ShoppingRequiredLine(BaseModel):
    food_item_id: uuid.UUID
    food_item_name: str
    quantity: Money
    unit: str
    estimated_cash: Money | None
    label: MetricLabel = MetricLabel.SHORTFALL
    cash_label: MetricLabel | None = None


class ShoppingRequiredMetric(BaseModel):
    key: str
    name: str
    quantity: Money
    quantity_label: MetricLabel = MetricLabel.SHORTFALL
    estimated_cash: Money | None
    cash_label: MetricLabel | None = None
    unit: Literal["mixed"] = "mixed"
    period_scope: PeriodScope = "week"
    help_text: str | None = None
    lines: list[ShoppingRequiredLine] = Field(default_factory=list)


class ExpiringSoonLot(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lot_id: uuid.UUID
    food_item_id: uuid.UUID
    food_item_name: str
    remaining_quantity: Money
    canonical_unit: str
    expiration_date: date | None
    days_until_expiration: int | None
    expiration_status: str


class ExpiringSoonMetric(CountMetric):
    lots: list[ExpiringSoonLot] = Field(default_factory=list)


class DashboardResponse(BaseModel):
    period: DashboardPeriodMeta
    inventory_value: MoneyMetric
    purchases: MoneyMetric
    consumed: MoneyMetric
    waste: MoneyMetric
    planned_meal_cost: PlannedMealCostMetric
    additional_shopping: ShoppingRequiredMetric
    planned_meals: CountMetric
    expiring_soon: ExpiringSoonMetric
