"""Atomic grocery-trip recording: header, lots, and purchase transactions."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.models import GroceryTrip
from app.schemas.grocery_trip import GroceryTripCommand, PurchaseLineCommand
from app.services.food_items import (
    FoodItemConflictError,
    FoodItemValidationError,
    create_food_item,
    get_food_item_or_raise,
)
from app.services.grocery_trip_errors import GroceryTripValidationError
from app.services.inventory_errors import InventoryValidationError
from app.services.inventory_lots import create_purchase_lot
from app.services.messages import QTY_POSITIVE
from app.services.units import (
    IncompatibleUnitError,
    UnknownUnitError,
    convert_units,
)

SOURCE_GROCERY_TRIP = "grocery_trip"


def _after_line_written(index: int) -> None:
    """Test hook: integration tests may monkeypatch this to inject failures."""
    return None


def record_grocery_trip(
    db: Session,
    household_id: uuid.UUID,
    user_id: uuid.UUID,
    command: GroceryTripCommand,
) -> GroceryTrip:
    """Persist a trip and all purchase lines in a single transaction.

    Any exception rolls back the GroceryTrip, inline FoodItems, lots, and
    inventory transactions.
    """
    if not command.purchase_lines:
        raise GroceryTripValidationError(
            "At least one purchase line is required",
            field="purchase_lines",
            code="required",
        )
    store = command.store.strip()
    if not store:
        raise GroceryTripValidationError(
            "store is required",
            field="store",
            code="required",
        )

    try:
        trip = GroceryTrip(
            household_id=household_id,
            store=store,
            purchase_date=command.purchase_date,
            notes=command.notes,
            created_by=user_id,
        )
        db.add(trip)
        db.flush()

        for index, line in enumerate(command.purchase_lines):
            _write_purchase_line(
                db,
                household_id,
                user_id,
                trip,
                line,
            )
            _after_line_written(index)

        db.commit()
    except Exception:
        db.rollback()
        raise

    from app.services.shopping_reconciliation import after_successful_mutation

    after_successful_mutation(db, household_id)
    db.refresh(trip)
    return trip


def _write_purchase_line(
    db: Session,
    household_id: uuid.UUID,
    user_id: uuid.UUID,
    trip: GroceryTrip,
    line: PurchaseLineCommand,
) -> None:
    food_item_id = _resolve_food_item_id(db, household_id, line)
    item = get_food_item_or_raise(db, household_id, food_item_id)
    entered_unit = (line.quantity_unit or item.canonical_unit).strip()
    try:
        qty_canonical = convert_units(
            line.actual_qty,
            entered_unit,
            item.canonical_unit,
        )
    except UnknownUnitError as exc:
        raise GroceryTripValidationError(
            str(exc),
            field="quantity_unit",
            code="unknown_unit",
        ) from exc
    except IncompatibleUnitError as exc:
        raise GroceryTripValidationError(
            str(exc),
            field="quantity_unit",
            code="incompatible_unit",
        ) from exc
    if qty_canonical <= 0:
        raise GroceryTripValidationError(
            "actual_qty must convert to a positive canonical quantity",
            field="actual_qty",
            code="invalid_quantity",
        )
    unit_cost = line.actual_total_price / qty_canonical
    if unit_cost <= 0:
        raise GroceryTripValidationError(
            QTY_POSITIVE,
            field="actual_total_price",
            code="invalid_cost",
        )

    try:
        create_purchase_lot(
            db,
            household_id,
            user_id,
            food_item_id=item.id,
            original_quantity=qty_canonical,
            total_purchase_cost=line.actual_total_price,
            canonical_unit=item.canonical_unit,
            purchase_date=trip.purchase_date,
            expiration_date=line.expiration_date,
            storage_location_id=line.storage_location_id,
            store=trip.store,
            notes=None,
            grocery_trip_id=trip.id,
            source_type=SOURCE_GROCERY_TRIP,
            source_id=trip.id,
            commit=False,
        )
    except InventoryValidationError as exc:
        raise GroceryTripValidationError(
            str(exc),
            field=exc.field,
            code=exc.code,
            validation=exc.validation,
        ) from exc
    except FoodItemNotFoundError as exc:
        raise GroceryTripValidationError(
            str(exc),
            field="food_item_id",
            code="not_found",
        ) from exc


def _resolve_food_item_id(
    db: Session,
    household_id: uuid.UUID,
    line: PurchaseLineCommand,
) -> uuid.UUID:
    if line.food_item_id is not None:
        get_food_item_or_raise(db, household_id, line.food_item_id)
        return line.food_item_id
    if line.inline_food_item is None:
        raise GroceryTripValidationError(
            "Each purchase line needs food_item_id or inline_food_item",
            field="food_item_id",
            code="required",
        )
    payload = line.inline_food_item
    try:
        item = create_food_item(
            db,
            household_id,
            name=payload.name,
            category_id=payload.category_id,
            canonical_unit=payload.canonical_unit,
            notes=payload.notes,
            commit=False,
        )
    except FoodItemValidationError as exc:
        raise GroceryTripValidationError(
            str(exc),
            field=exc.field or "inline_food_item",
            code=exc.code,
            validation=exc.validation,
        ) from exc
    except FoodItemConflictError as exc:
        raise GroceryTripValidationError(
            str(exc),
            field="inline_food_item.name",
            code="conflict",
        ) from exc
    return item.id
