"""Read-only household dashboard projection. Never persists dashboard balances."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import FoodItem, InventoryLot, InventoryTransaction
from app.models.meal_plan import MealPlanInstance, MealPlanStatus
from app.models.shopping_list import ShoppingListItem, ShoppingListSourceType
from app.schemas.dashboard import (
    CountMetric,
    DashboardPeriod,
    DashboardPeriodMeta,
    DashboardResponse,
    ExpiringSoonLot,
    ExpiringSoonMetric,
    MetricLabel,
    MoneyMetric,
    PlannedMealCostBreakdown,
    PlannedMealCostMetric,
    ShoppingRequiredLine,
    ShoppingRequiredMetric,
)
from app.services.inventory_aggregates import list_aggregates
from app.services.inventory_expiration import (
    USE_SOON_DAYS,
    days_until_expiration,
    expiration_status,
)
from app.services.inventory_queries import list_expiring_soon_lots
from app.services.recipe_preview import estimate_fifo_cost


ZERO = Decimal("0")
TXN_PURCHASE = "purchase"
TXN_WASTE = "waste"
TXN_COOK_ISSUE = "cook_issue"
TXN_COOK_CORRECTION = "cook_correction"
COOK_TYPES = (TXN_COOK_ISSUE, TXN_COOK_CORRECTION)


def _as_decimal(value: object | None) -> Decimal:
    if value is None:
        return ZERO
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _today_utc() -> date:
    return datetime.now(timezone.utc).date()


def month_bounds(today: date, *, last: bool = False) -> tuple[date, date]:
    first = today.replace(day=1)
    if last:
        last_of_prev = first - timedelta(days=1)
        start = last_of_prev.replace(day=1)
        end = last_of_prev
        return start, end
    if today.month == 12:
        next_first = date(today.year + 1, 1, 1)
    else:
        next_first = date(today.year, today.month + 1, 1)
    return first, next_first - timedelta(days=1)


def week_bounds(today: date, *, last: bool = False) -> tuple[date, date]:
    monday = today - timedelta(days=today.weekday())
    if last:
        monday = monday - timedelta(days=7)
    sunday = monday + timedelta(days=6)
    return monday, sunday


def resolve_windows(
    period: DashboardPeriod,
    *,
    today: date | None = None,
) -> DashboardPeriodMeta:
    current = today or _today_utc()
    month_last = period == DashboardPeriod.LAST_MONTH
    week_last = period == DashboardPeriod.LAST_WEEK
    month_start, month_end = month_bounds(current, last=month_last)
    week_start, week_end = week_bounds(current, last=week_last)
    return DashboardPeriodMeta(
        requested=period,
        month_start=month_start,
        month_end=month_end,
        week_start=week_start,
        week_end=week_end,
    )


def _dt_range(start: date, end_inclusive: date) -> tuple[datetime, datetime]:
    begin = datetime.combine(start, time.min, tzinfo=timezone.utc)
    end = datetime.combine(end_inclusive + timedelta(days=1), time.min, tzinfo=timezone.utc)
    return begin, end


def _sum_cost_delta(
    db: Session,
    household_id: uuid.UUID,
    types: tuple[str, ...],
    start: date,
    end: date,
    *,
    negate: bool = False,
) -> Decimal:
    begin, finish = _dt_range(start, end)
    total = db.scalar(
        select(func.coalesce(func.sum(InventoryTransaction.cost_delta), 0)).where(
            InventoryTransaction.household_id == household_id,
            InventoryTransaction.transaction_type.in_(types),
            InventoryTransaction.created_at >= begin,
            InventoryTransaction.created_at < finish,
        )
    )
    value = _as_decimal(total)
    if negate:
        return -value
    return value


def inventory_value(db: Session, household_id: uuid.UUID) -> Decimal:
    total = db.scalar(
        select(
            func.coalesce(
                func.sum(InventoryLot.remaining_quantity * InventoryLot.unit_cost),
                0,
            )
        ).where(
            InventoryLot.household_id == household_id,
            InventoryLot.remaining_quantity > 0,
        )
    )
    return _as_decimal(total)


def last_known_unit_cost(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
) -> Decimal | None:
    lot = db.scalars(
        select(InventoryLot)
        .where(
            InventoryLot.household_id == household_id,
            InventoryLot.food_item_id == food_item_id,
            InventoryLot.unit_cost > 0,
        )
        .order_by(InventoryLot.purchase_date.desc(), InventoryLot.created_at.desc())
        .limit(1)
    ).first()
    if lot is None:
        return None
    cost = _as_decimal(lot.unit_cost)
    return cost if cost > 0 else None


def planned_meal_count(
    db: Session,
    household_id: uuid.UUID,
    week_start: date,
    week_end: date,
) -> int:
    total = db.scalar(
        select(func.count()).select_from(MealPlanInstance).where(
            MealPlanInstance.household_id == household_id,
            MealPlanInstance.status == MealPlanStatus.PLANNED,
            MealPlanInstance.planned_date >= week_start,
            MealPlanInstance.planned_date <= week_end,
        )
    )
    return int(total or 0)


@dataclass(slots=True)
class ShoppingProjection:
    quantity: Decimal = ZERO
    estimated_cash: Decimal | None = None
    lines: list[ShoppingRequiredLine] = field(default_factory=list)


def additional_shopping(
    db: Session,
    household_id: uuid.UUID,
) -> ShoppingProjection:
    statement = (
        select(ShoppingListItem, FoodItem.name, FoodItem.canonical_unit)
        .join(FoodItem, FoodItem.id == ShoppingListItem.food_item_id)
        .where(
            ShoppingListItem.household_id == household_id,
            ShoppingListItem.source_type == ShoppingListSourceType.MEAL_PLAN_DERIVED,
        )
        .order_by(FoodItem.name.asc())
    )
    projection = ShoppingProjection()
    cash_total = ZERO
    has_cash = False
    for item, name, canonical_unit in db.execute(statement):
        qty = _as_decimal(item.required_quantity)
        if qty <= 0:
            continue
        unit_cost = last_known_unit_cost(db, household_id, item.food_item_id)
        cash = (qty * unit_cost) if unit_cost is not None else None
        if cash is not None:
            cash_total += cash
            has_cash = True
        projection.quantity += qty
        projection.lines.append(
            ShoppingRequiredLine(
                food_item_id=item.food_item_id,
                food_item_name=name,
                quantity=qty,
                unit=item.unit or canonical_unit,
                estimated_cash=cash,
                label=MetricLabel.SHORTFALL,
                cash_label=MetricLabel.ESTIMATED if cash is not None else None,
            )
        )
    projection.estimated_cash = cash_total if has_cash else None
    return projection


def planned_cost_split(
    db: Session,
    household_id: uuid.UUID,
) -> tuple[Decimal, Decimal]:
    """Stocked allocated FIFO estimate vs unresolved shortfall qty (household-wide)."""
    stocked_cost = ZERO
    shortfall_qty = ZERO
    for row in list_aggregates(db, household_id):
        if row.allocated <= 0:
            continue
        shortfall_qty += row.shortfall
        stocked_qty = row.actual if row.actual < row.allocated else row.allocated
        if stocked_qty <= 0:
            continue
        estimate = estimate_fifo_cost(db, household_id, row.food_item_id, stocked_qty)
        if estimate.cost is not None:
            stocked_cost += estimate.cost
    return stocked_cost, shortfall_qty


def get_dashboard(
    db: Session,
    household_id: uuid.UUID,
    *,
    period: DashboardPeriod = DashboardPeriod.CURRENT,
    today: date | None = None,
) -> DashboardResponse:
    meta = resolve_windows(period, today=today)
    value = inventory_value(db, household_id)
    purchases = _sum_cost_delta(
        db,
        household_id,
        (TXN_PURCHASE,),
        meta.month_start,
        meta.month_end,
    )
    consumed = _sum_cost_delta(
        db,
        household_id,
        COOK_TYPES,
        meta.month_start,
        meta.month_end,
        negate=True,
    )
    waste = _sum_cost_delta(
        db,
        household_id,
        (TXN_WASTE,),
        meta.month_start,
        meta.month_end,
        negate=True,
    )
    stocked_cost, shortfall_qty = planned_cost_split(db, household_id)
    shopping = additional_shopping(db, household_id)
    meals = planned_meal_count(db, household_id, meta.week_start, meta.week_end)
    lots = list_expiring_soon_lots(db, household_id, use_soon_days=USE_SOON_DAYS)
    today_date = today or _today_utc()
    expiring_rows = [
        ExpiringSoonLot(
            lot_id=lot.id,
            food_item_id=lot.food_item_id,
            food_item_name=lot.food_item.name if lot.food_item is not None else "",
            remaining_quantity=_as_decimal(lot.remaining_quantity),
            canonical_unit=lot.canonical_unit,
            expiration_date=lot.expiration_date,
            days_until_expiration=days_until_expiration(
                lot.expiration_date, today=today_date
            ),
            expiration_status=expiration_status(
                lot.expiration_date, today=today_date
            ),
        )
        for lot in lots
    ]
    return serialize_dashboard(
        meta=meta,
        inventory_value=value,
        purchases=purchases,
        consumed=consumed,
        waste=waste,
        stocked_cost=stocked_cost,
        shortfall_qty=shortfall_qty,
        shopping=shopping,
        planned_meals=meals,
        expiring=expiring_rows,
    )


def serialize_dashboard(
    *,
    meta: DashboardPeriodMeta,
    inventory_value: Decimal,
    purchases: Decimal,
    consumed: Decimal,
    waste: Decimal,
    stocked_cost: Decimal,
    shortfall_qty: Decimal,
    shopping: ShoppingProjection,
    planned_meals: int,
    expiring: list[ExpiringSoonLot],
) -> DashboardResponse:
    """Map verified aggregates into the labeled dashboard DTO. No KPI math here."""
    return DashboardResponse(
        period=meta,
        inventory_value=MoneyMetric(
            key="inventory_value",
            name="Current Inventory Value",
            value=inventory_value,
            label=MetricLabel.ACTUAL,
            period_scope="current",
            help_text="FIFO cost basis of remaining lots.",
        ),
        purchases=MoneyMetric(
            key="purchases",
            name="Purchases This Month",
            value=purchases,
            label=MetricLabel.ACTUAL,
            period_scope="month",
            help_text="Acquisition cost from purchase transactions.",
        ),
        consumed=MoneyMetric(
            key="consumed",
            name="Food Consumed Through Cooked Meals This Month",
            value=consumed,
            label=MetricLabel.ACTUAL,
            period_scope="month",
            help_text="FIFO cost issued to cooked meals, including corrections.",
        ),
        waste=MoneyMetric(
            key="waste",
            name="Food Waste This Month",
            value=waste,
            label=MetricLabel.ACTUAL,
            period_scope="month",
            help_text="FIFO cost of waste transactions.",
        ),
        planned_meal_cost=PlannedMealCostMetric(
            key="planned_meal_cost",
            name="Planned Meal Cost This Week",
            value=stocked_cost,
            label=MetricLabel.ESTIMATED,
            period_scope="week",
            help_text="Estimated FIFO value of stocked Allocated quantities. Unresolved Shortfall is not cash.",
            breakdown=PlannedMealCostBreakdown(
                stocked_cost=stocked_cost,
                unresolved_shortfall_qty=shortfall_qty,
            ),
        ),
        additional_shopping=ShoppingRequiredMetric(
            key="additional_shopping",
            name="Additional Shopping Required for Planned Meals",
            quantity=shopping.quantity,
            estimated_cash=shopping.estimated_cash,
            cash_label=(
                MetricLabel.ESTIMATED if shopping.estimated_cash is not None else None
            ),
            help_text="Shortfall quantity is authoritative. Cash is Estimated only when a prior unit cost exists.",
            lines=shopping.lines,
        ),
        planned_meals=CountMetric(
            key="planned_meals",
            name="Planned Meals This Week",
            value=planned_meals,
            label=MetricLabel.ACTUAL,
            period_scope="week",
            help_text="Count of active PLANNED instances in the week.",
        ),
        expiring_soon=ExpiringSoonMetric(
            key="expiring_soon",
            name="Items Expiring Soon",
            value=len(expiring),
            label=MetricLabel.ACTUAL,
            period_scope="current",
            help_text="Lots at or past the use-soon threshold.",
            lots=expiring,
        ),
    )
