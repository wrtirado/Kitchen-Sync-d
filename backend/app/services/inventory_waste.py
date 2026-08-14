from datetime import datetime, timezone
from decimal import Decimal
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import InventoryLot, InventoryTransaction
from app.schemas.inventory import WasteReason
from app.services.fifo import consume_inventory, load_food_item_or_raise
from app.services.inventory_aggregates import get_aggregate
from app.services.inventory_errors import InventoryValidationError
from app.services.messages import QTY_POSITIVE
from app.services.units import convert_units, validate_canonical_unit, validate_unit_compatibility


TXN_WASTE = "waste"
SOURCE_WASTE = "waste"


def _as_decimal(value: Decimal | int | str) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def record_waste(
    db: Session,
    household_id: uuid.UUID,
    user_id: uuid.UUID,
    food_item_id: uuid.UUID,
    quantity: Decimal,
    reason: str,
    notes: str | None,
    canonical_unit: str,
) -> dict:
    qty = _as_decimal(quantity)
    if qty <= 0:
        raise InventoryValidationError(
            QTY_POSITIVE,
            field="quantity",
            code="invalid_quantity",
        )
    try:
        waste_reason = WasteReason(reason)
    except ValueError as exc:
        raise InventoryValidationError(
            "reason must be Spoiled, Discarded, Giveaway, or Correction",
            field="reason",
            code="invalid_reason",
        ) from exc

    item = load_food_item_or_raise(db, household_id, food_item_id)
    unit_check = validate_canonical_unit(canonical_unit)
    if not unit_check.ok:
        raise InventoryValidationError(
            unit_check.reason or "Invalid canonical unit",
            field="canonical_unit",
            code=unit_check.code,
            validation=unit_check,
        )
    compatibility = validate_unit_compatibility(canonical_unit, item.canonical_unit)
    if not compatibility.ok:
        raise InventoryValidationError(
            compatibility.reason or "Unit is not compatible with this food item",
            field="canonical_unit",
            code=compatibility.code,
            validation=compatibility,
        )
    qty_canonical = convert_units(qty, canonical_unit, item.canonical_unit)
    cleaned_notes = notes.strip() if notes is not None else None
    if cleaned_notes == "":
        cleaned_notes = None

    result = consume_inventory(
        db,
        household_id,
        food_item_id,
        qty_canonical,
        canonical_unit=item.canonical_unit,
    )
    lots_by_id = {
        lot.id: lot
        for lot in db.scalars(
            select(InventoryLot).where(
                InventoryLot.id.in_([row.lot_id for row in result.lot_breakdown])
            )
        ).all()
    }
    for row in result.lot_breakdown:
        lot = lots_by_id[row.lot_id]
        lot.remaining_quantity = _as_decimal(lot.remaining_quantity) - row.quantity_consumed
        lot.updated_at = _utcnow()
        db.add(
            InventoryTransaction(
                household_id=household_id,
                food_item_id=food_item_id,
                inventory_lot_id=lot.id,
                transaction_type=TXN_WASTE,
                quantity_delta=-row.quantity_consumed,
                cost_delta=-row.cost_consumed,
                source_type=SOURCE_WASTE,
                source_id=None,
                reason=waste_reason.value,
                created_by=user_id,
            )
        )

    db.commit()
    from app.services.shopping_reconciliation import after_successful_mutation

    after_successful_mutation(db, household_id)
    aggregate = get_aggregate(db, household_id, food_item_id)
    return {
        "food_item_id": food_item_id,
        "quantity": qty,
        "canonical_unit": item.canonical_unit,
        "reason": waste_reason,
        "notes": cleaned_notes,
        "cost_wasted": result.total_cost,
        "fifo_breakdown": list(result.lot_breakdown),
        "actual": aggregate.actual,
        "value": aggregate.value,
    }
