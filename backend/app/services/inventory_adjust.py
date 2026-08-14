from datetime import datetime, timezone
from decimal import Decimal
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import InventoryLot, InventoryTransaction
from app.services.fifo import FifoLotBreakdown, consume_inventory, load_food_item_or_raise
from app.services.inventory_aggregates import get_aggregate
from app.services.inventory_errors import InventoryValidationError
from app.services.units import convert_units, validate_canonical_unit, validate_unit_compatibility


TXN_MANUAL_ADJUSTMENT = "manual_adjustment"
SOURCE_MANUAL = "manual"


def _as_decimal(value: Decimal | int | str) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _today_utc():
    return _utcnow().date()


def _assert_unit(requested: str, item_unit: str) -> str:
    unit_check = validate_canonical_unit(requested)
    if not unit_check.ok:
        raise InventoryValidationError(
            unit_check.reason or "Invalid canonical unit",
            field="canonical_unit",
            code=unit_check.code,
            validation=unit_check,
        )
    compatibility = validate_unit_compatibility(requested, item_unit)
    if not compatibility.ok:
        raise InventoryValidationError(
            compatibility.reason or "Unit is not compatible with this food item",
            field="canonical_unit",
            code=compatibility.code,
            validation=compatibility,
        )
    assert unit_check.unit is not None
    return unit_check.unit


def _apply_decrease(
    db: Session,
    household_id: uuid.UUID,
    user_id: uuid.UUID,
    food_item_id: uuid.UUID,
    quantity: Decimal,
    canonical_unit: str,
    reason: str,
    notes: str | None,
) -> list[FifoLotBreakdown]:
    result = consume_inventory(
        db,
        household_id,
        food_item_id,
        quantity,
        canonical_unit=canonical_unit,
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
                transaction_type=TXN_MANUAL_ADJUSTMENT,
                quantity_delta=-row.quantity_consumed,
                cost_delta=-row.cost_consumed,
                source_type=SOURCE_MANUAL,
                source_id=None,
                reason=reason,
                created_by=user_id,
            )
        )
    return list(result.lot_breakdown)


def adjust_inventory(
    db: Session,
    household_id: uuid.UUID,
    user_id: uuid.UUID,
    food_item_id: uuid.UUID,
    quantity_delta: Decimal,
    reason: str,
    notes: str | None,
    canonical_unit: str,
) -> dict:
    delta = _as_decimal(quantity_delta)
    if delta == 0:
        raise InventoryValidationError(
            "quantity_delta must be nonzero",
            field="quantity_delta",
            code="invalid_quantity",
        )
    cleaned_reason = reason.strip()
    if not cleaned_reason:
        raise InventoryValidationError(
            "reason is required",
            field="reason",
            code="required",
        )
    cleaned_notes = notes.strip() if notes is not None else None
    if cleaned_notes == "":
        cleaned_notes = None

    item = load_food_item_or_raise(db, household_id, food_item_id)
    _assert_unit(canonical_unit, item.canonical_unit)
    qty_canonical = convert_units(abs(delta), canonical_unit, item.canonical_unit)

    breakdown: list[FifoLotBreakdown] = []
    if delta > 0:
        lot = InventoryLot(
            household_id=household_id,
            food_item_id=food_item_id,
            grocery_trip_id=None,
            original_quantity=qty_canonical,
            remaining_quantity=qty_canonical,
            canonical_unit=item.canonical_unit,
            total_purchase_cost=Decimal("0"),
            unit_cost=Decimal("0"),
            purchase_date=_today_utc(),
            expiration_date=None,
            storage_location_id=None,
            store=None,
            notes=cleaned_notes,
        )
        db.add(lot)
        db.flush()
        db.add(
            InventoryTransaction(
                household_id=household_id,
                food_item_id=food_item_id,
                inventory_lot_id=lot.id,
                transaction_type=TXN_MANUAL_ADJUSTMENT,
                quantity_delta=qty_canonical,
                cost_delta=Decimal("0"),
                source_type=SOURCE_MANUAL,
                source_id=None,
                reason=cleaned_reason,
                created_by=user_id,
            )
        )
        breakdown = [
            FifoLotBreakdown(
                lot_id=lot.id,
                quantity_consumed=qty_canonical,
                cost_consumed=Decimal("0"),
            )
        ]
    else:
        breakdown = _apply_decrease(
            db,
            household_id,
            user_id,
            food_item_id,
            qty_canonical,
            item.canonical_unit,
            cleaned_reason,
            cleaned_notes,
        )

    db.commit()
    from app.services.shopping_reconciliation import after_successful_mutation

    after_successful_mutation(db, household_id)
    aggregate = get_aggregate(db, household_id, food_item_id)
    return {
        "food_item_id": food_item_id,
        "quantity_delta": delta,
        "canonical_unit": item.canonical_unit,
        "reason": cleaned_reason,
        "notes": cleaned_notes,
        "fifo_breakdown": breakdown,
        "actual": aggregate.actual,
        "value": aggregate.value,
    }
