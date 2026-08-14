"""Read-only cooked meal history queries."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import CookedMealCost, InventoryTransaction
from app.models.meal_plan import (
    MealPlanIngredient,
    MealPlanInstance,
    MealPlanStatus,
)
from app.services.correct_meal import cook_related_transactions
from app.services.food_items import get_food_item
from app.services.meal_plan_errors import MealPlanNotFoundError


ZERO = Decimal("0")


def _as_decimal(value: object) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def list_cooked_instances(
    db: Session,
    household_id: uuid.UUID,
    *,
    cooked_from: date | None = None,
    cooked_to: date | None = None,
) -> list[MealPlanInstance]:
    statement = (
        select(MealPlanInstance)
        .options(
            selectinload(MealPlanInstance.ingredients).selectinload(
                MealPlanIngredient.food_item
            ),
            selectinload(MealPlanInstance.cooked_cost),
            selectinload(MealPlanInstance.corrections),
        )
        .where(
            MealPlanInstance.household_id == household_id,
            MealPlanInstance.status == MealPlanStatus.COOKED,
        )
    )
    if cooked_from is not None:
        start = datetime.combine(cooked_from, datetime.min.time(), tzinfo=timezone.utc)
        statement = statement.where(MealPlanInstance.cooked_at >= start)
    if cooked_to is not None:
        end = datetime.combine(cooked_to, datetime.max.time(), tzinfo=timezone.utc)
        statement = statement.where(MealPlanInstance.cooked_at <= end)
    statement = statement.order_by(
        MealPlanInstance.cooked_at.desc(),
        MealPlanInstance.created_at.desc(),
    )
    return list(db.scalars(statement).all())


def get_cooked_instance(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
) -> MealPlanInstance:
    instance = db.scalar(
        select(MealPlanInstance)
        .options(
            selectinload(MealPlanInstance.ingredients).selectinload(
                MealPlanIngredient.food_item
            ),
            selectinload(MealPlanInstance.cooked_cost),
            selectinload(MealPlanInstance.corrections),
        )
        .where(
            MealPlanInstance.household_id == household_id,
            MealPlanInstance.id == instance_id,
            MealPlanInstance.status == MealPlanStatus.COOKED,
        )
    )
    if instance is None:
        raise MealPlanNotFoundError("Cooked meal not found")
    return instance


def lot_breakdown_for_instance(
    db: Session,
    household_id: uuid.UUID,
    instance: MealPlanInstance,
) -> list[dict]:
    txs = cook_related_transactions(db, instance.id)
    rows: list[dict] = []
    for tx in txs:
        item = get_food_item(db, household_id, tx.food_item_id)
        rows.append(
            {
                "transaction_id": tx.id,
                "food_item_id": tx.food_item_id,
                "food_item_name": item.name if item is not None else "",
                "inventory_lot_id": tx.inventory_lot_id,
                "transaction_type": tx.transaction_type,
                "source_type": tx.source_type,
                "source_id": tx.source_id,
                "quantity_delta": _as_decimal(tx.quantity_delta),
                "cost_delta": _as_decimal(tx.cost_delta),
                "created_at": tx.created_at,
            }
        )
    return rows


def actual_quantities(
    txs: list[InventoryTransaction],
) -> dict[uuid.UUID, Decimal]:
    totals: dict[uuid.UUID, Decimal] = {}
    for tx in txs:
        totals[tx.food_item_id] = totals.get(tx.food_item_id, ZERO) + (
            -_as_decimal(tx.quantity_delta)
        )
    return totals


def cost_total(instance: MealPlanInstance) -> Decimal | None:
    if instance.cooked_cost is not None:
        return _as_decimal(instance.cooked_cost.total_actual_cost)
    return None
