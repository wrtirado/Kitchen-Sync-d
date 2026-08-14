from datetime import date
from decimal import Decimal
import uuid

from sqlalchemy.orm import Session

from app.models import InventoryLot, InventoryTransaction
from app.services.fifo import load_food_item_or_raise
from app.services.inventory_errors import InventoryValidationError
from app.services.locations import get_location
from app.services.messages import QTY_POSITIVE
from app.services.units import convert_units, validate_canonical_unit, validate_unit_compatibility


TXN_PURCHASE = "purchase"
SOURCE_MANUAL = "manual"


def _as_decimal(value: Decimal | int | str) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def create_purchase_lot(
    db: Session,
    household_id: uuid.UUID,
    user_id: uuid.UUID,
    *,
    food_item_id: uuid.UUID,
    original_quantity: Decimal,
    total_purchase_cost: Decimal,
    canonical_unit: str,
    purchase_date: date,
    expiration_date: date | None = None,
    storage_location_id: uuid.UUID | None = None,
    store: str | None = None,
    notes: str | None = None,
    grocery_trip_id: uuid.UUID | None = None,
    source_type: str = SOURCE_MANUAL,
    source_id: uuid.UUID | None = None,
    commit: bool = True,
) -> InventoryLot:
    qty = _as_decimal(original_quantity)
    cost = _as_decimal(total_purchase_cost)
    if qty <= 0:
        raise InventoryValidationError(
            QTY_POSITIVE,
            field="original_quantity",
            code="invalid_quantity",
        )
    if cost < 0:
        raise InventoryValidationError(
            "total_purchase_cost cannot be negative",
            field="total_purchase_cost",
            code="invalid_cost",
        )
    if expiration_date is not None and expiration_date < purchase_date:
        raise InventoryValidationError(
            "expiration_date cannot be before purchase_date",
            field="expiration_date",
            code="invalid_date",
        )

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
    unit_cost = cost / qty_canonical

    if storage_location_id is not None:
        location = get_location(db, household_id, storage_location_id)
        if location is None:
            raise InventoryValidationError(
                "storage_location_id must belong to the household",
                field="storage_location_id",
                code="cross_household_location",
            )

    cleaned_store = store.strip() if store is not None else None
    if cleaned_store == "":
        cleaned_store = None
    cleaned_notes = notes.strip() if notes is not None else None
    if cleaned_notes == "":
        cleaned_notes = None

    lot = InventoryLot(
        household_id=household_id,
        food_item_id=food_item_id,
        grocery_trip_id=grocery_trip_id,
        original_quantity=qty_canonical,
        remaining_quantity=qty_canonical,
        canonical_unit=item.canonical_unit,
        total_purchase_cost=cost,
        unit_cost=unit_cost,
        purchase_date=purchase_date,
        expiration_date=expiration_date,
        storage_location_id=storage_location_id,
        store=cleaned_store,
        notes=cleaned_notes,
    )
    db.add(lot)
    db.flush()
    db.add(
        InventoryTransaction(
            household_id=household_id,
            food_item_id=food_item_id,
            inventory_lot_id=lot.id,
            transaction_type=TXN_PURCHASE,
            quantity_delta=qty_canonical,
            cost_delta=cost,
            source_type=source_type,
            source_id=source_id,
            reason=None,
            created_by=user_id,
        )
    )
    if commit:
        db.commit()
        db.refresh(lot)
        from app.services.shopping_reconciliation import after_successful_mutation

        after_successful_mutation(db, household_id)
    else:
        db.flush()
    return lot
