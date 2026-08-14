"""FIFO consumption planner.

Caller owns the Session/transaction. This module never commits and never
mutates lot remaining_quantity — it returns a breakdown for the caller to apply.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import FoodItem, InventoryLot
from app.services.food_items import get_food_item
from app.services.inventory_errors import (
    InsufficientInventoryError,
    InventoryNotFoundError,
    InventoryValidationError,
)
from app.services.messages import QTY_POSITIVE
from app.services.units import (
    convert_units,
    validate_canonical_unit,
    validate_unit_compatibility,
)


@dataclass(frozen=True, slots=True)
class FifoLotBreakdown:
    lot_id: uuid.UUID
    quantity_consumed: Decimal
    cost_consumed: Decimal


@dataclass(frozen=True, slots=True)
class FifoResult:
    total_cost: Decimal
    lot_breakdown: tuple[FifoLotBreakdown, ...]


def _as_decimal(value: Decimal | int | str) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _quantity_in_item_unit(
    quantity: Decimal,
    requested_unit: str,
    item_unit: str,
) -> Decimal:
    unit_check = validate_canonical_unit(requested_unit)
    if not unit_check.ok:
        raise InventoryValidationError(
            unit_check.reason or "Invalid canonical unit",
            field="canonical_unit",
            code=unit_check.code,
            validation=unit_check,
        )
    compatibility = validate_unit_compatibility(requested_unit, item_unit)
    if not compatibility.ok:
        raise InventoryValidationError(
            compatibility.reason or "Unit is not compatible with this food item",
            field="canonical_unit",
            code=compatibility.code,
            validation=compatibility,
        )
    return convert_units(quantity, requested_unit, item_unit)


def consume_inventory(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
    quantity: Decimal,
    *,
    canonical_unit: str,
) -> FifoResult:
    """Plan FIFO consumption. Does not update lots or commit."""
    qty = _as_decimal(quantity)
    if qty <= 0:
        raise InventoryValidationError(
            QTY_POSITIVE,
            field="quantity",
            code="invalid_quantity",
        )

    item = get_food_item(db, household_id, food_item_id)
    if item is None:
        raise InventoryNotFoundError("Food item not found")

    remaining = _quantity_in_item_unit(qty, canonical_unit, item.canonical_unit)

    lots = list(
        db.scalars(
            select(InventoryLot)
            .where(
                InventoryLot.household_id == household_id,
                InventoryLot.food_item_id == food_item_id,
                InventoryLot.remaining_quantity > 0,
            )
            .order_by(
                InventoryLot.purchase_date.asc(),
                InventoryLot.created_at.asc(),
                InventoryLot.id.asc(),
            )
            .with_for_update()
        ).all()
    )

    breakdown: list[FifoLotBreakdown] = []
    total_cost = Decimal("0")

    for lot in lots:
        if remaining <= 0:
            break
        available = _as_decimal(lot.remaining_quantity)
        taken = available if available <= remaining else remaining
        cost = taken * _as_decimal(lot.unit_cost)
        breakdown.append(
            FifoLotBreakdown(
                lot_id=lot.id,
                quantity_consumed=taken,
                cost_consumed=cost,
            )
        )
        total_cost += cost
        remaining -= taken

    if remaining > 0:
        raise InsufficientInventoryError(shortfall=remaining)

    return FifoResult(
        total_cost=total_cost,
        lot_breakdown=tuple(breakdown),
    )


def load_food_item_or_raise(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
) -> FoodItem:
    item = get_food_item(db, household_id, food_item_id)
    if item is None:
        raise InventoryNotFoundError("Food item not found")
    return item
