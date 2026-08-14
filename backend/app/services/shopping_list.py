"""Active shopping list: derived shortfall lines plus independent manuals."""

from __future__ import annotations

from decimal import Decimal
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import FoodItem
from app.models.shopping_list import ShoppingListItem, ShoppingListSourceType
from app.schemas.shopping_list import ShoppingListItemUpdate, ShoppingListManualCreate
from app.services.food_items import get_food_item_or_raise
from app.services.inventory_aggregates import list_aggregates
from app.services.shopping_list_errors import (
    ShoppingListConflictError,
    ShoppingListNotFoundError,
    ShoppingListValidationError,
)
from app.services.units import validate_canonical_unit, validate_unit_compatibility


MEAL_DRIVEN_IMMUTABLE_FIELDS = frozenset(
    {
        "required_quantity",
        "unit",
        "food_item_id",
        "source_type",
        "manual_quantity",
    }
)


def _as_decimal(value: Decimal | int | str) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _assert_unit(unit: str, item_unit: str) -> str:
    unit_check = validate_canonical_unit(unit)
    if not unit_check.ok:
        raise ShoppingListValidationError(
            unit_check.reason or "Invalid unit",
            field="unit",
            code=unit_check.code,
            validation=unit_check,
        )
    compatibility = validate_unit_compatibility(unit, item_unit)
    if not compatibility.ok:
        raise ShoppingListValidationError(
            compatibility.reason or "Unit is not compatible with this food item",
            field="unit",
            code=compatibility.code,
            validation=compatibility,
        )
    assert unit_check.unit is not None
    return unit_check.unit


def derived_lines_from_shortfall(
    db: Session,
    household_id: uuid.UUID,
) -> dict[uuid.UUID, tuple[Decimal, str]]:
    """Group household shortfalls into one canonical qty/unit per food item."""
    derived: dict[uuid.UUID, tuple[Decimal, str]] = {}
    for row in list_aggregates(db, household_id):
        if row.shortfall <= 0:
            continue
        previous = derived.get(row.food_item_id)
        if previous is None:
            derived[row.food_item_id] = (row.shortfall, row.canonical_unit)
        else:
            derived[row.food_item_id] = (
                previous[0] + row.shortfall,
                row.canonical_unit,
            )
    return derived


def list_shopping_items(
    db: Session,
    household_id: uuid.UUID,
) -> list[ShoppingListItem]:
    statement = (
        select(ShoppingListItem)
        .options(selectinload(ShoppingListItem.food_item))
        .where(ShoppingListItem.household_id == household_id)
        .join(FoodItem, FoodItem.id == ShoppingListItem.food_item_id)
    )
    rows = list(db.scalars(statement).unique().all())
    rows.sort(
        key=lambda row: (
            0 if row.source_type == ShoppingListSourceType.MEAL_PLAN_DERIVED else 1,
            (row.food_item.name if row.food_item is not None else "").lower(),
            str(row.food_item_id),
        )
    )
    return rows


def get_shopping_item(
    db: Session,
    household_id: uuid.UUID,
    item_id: uuid.UUID,
) -> ShoppingListItem | None:
    return db.scalar(
        select(ShoppingListItem)
        .options(selectinload(ShoppingListItem.food_item))
        .where(
            ShoppingListItem.id == item_id,
            ShoppingListItem.household_id == household_id,
        )
    )


def get_shopping_item_or_raise(
    db: Session,
    household_id: uuid.UUID,
    item_id: uuid.UUID,
) -> ShoppingListItem:
    item = get_shopping_item(db, household_id, item_id)
    if item is None:
        raise ShoppingListNotFoundError("Shopping list item not found")
    return item


def get_item_by_food_and_source(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
    source_type: ShoppingListSourceType,
) -> ShoppingListItem | None:
    return db.scalar(
        select(ShoppingListItem).where(
            ShoppingListItem.household_id == household_id,
            ShoppingListItem.food_item_id == food_item_id,
            ShoppingListItem.source_type == source_type,
        )
    )


def list_meal_driven_items(
    db: Session,
    household_id: uuid.UUID,
) -> list[ShoppingListItem]:
    return list(
        db.scalars(
            select(ShoppingListItem).where(
                ShoppingListItem.household_id == household_id,
                ShoppingListItem.source_type
                == ShoppingListSourceType.MEAL_PLAN_DERIVED,
            )
        ).all()
    )


def reconcile_from_shortfall(
    db: Session,
    household_id: uuid.UUID,
    *,
    commit: bool = True,
) -> list[ShoppingListItem]:
    """Rewrite meal-driven lines from the current Shortfall snapshot.

    Manual rows are never created, updated, or deleted here.
    """
    derived = derived_lines_from_shortfall(db, household_id)
    existing = {
        row.food_item_id: row for row in list_meal_driven_items(db, household_id)
    }

    for food_item_id in sorted(derived, key=lambda value: str(value)):
        quantity, unit = derived[food_item_id]
        row = existing.get(food_item_id)
        if row is None:
            db.add(
                ShoppingListItem(
                    household_id=household_id,
                    food_item_id=food_item_id,
                    source_type=ShoppingListSourceType.MEAL_PLAN_DERIVED,
                    required_quantity=quantity,
                    unit=unit,
                    manual_quantity=None,
                    checked=False,
                    notes=None,
                )
            )
            continue
        if row.required_quantity != quantity or row.unit != unit:
            row.required_quantity = quantity
            row.unit = unit

    for food_item_id, row in existing.items():
        if food_item_id not in derived:
            db.delete(row)

    if commit:
        db.commit()
    else:
        db.flush()
    return list_shopping_items(db, household_id)


def create_manual_item(
    db: Session,
    household_id: uuid.UUID,
    payload: ShoppingListManualCreate,
    *,
    commit: bool = True,
) -> ShoppingListItem:
    food_item = get_food_item_or_raise(db, household_id, payload.food_item_id)
    unit = _assert_unit(payload.unit, food_item.canonical_unit)

    duplicate = get_item_by_food_and_source(
        db,
        household_id,
        payload.food_item_id,
        ShoppingListSourceType.MANUAL,
    )
    if duplicate is not None:
        raise ShoppingListConflictError(
            "A manual shopping list item already exists for this food item"
        )

    item = ShoppingListItem(
        household_id=household_id,
        food_item_id=payload.food_item_id,
        source_type=ShoppingListSourceType.MANUAL,
        required_quantity=_as_decimal(payload.required_quantity),
        unit=unit,
        manual_quantity=(
            _as_decimal(payload.manual_quantity)
            if payload.manual_quantity is not None
            else None
        ),
        checked=False,
        notes=payload.notes.strip() if payload.notes else None,
    )
    if item.notes == "":
        item.notes = None
    db.add(item)
    try:
        if commit:
            db.commit()
            db.refresh(item)
        else:
            db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ShoppingListConflictError(
            "A manual shopping list item already exists for this food item"
        ) from exc
    return get_shopping_item_or_raise(db, household_id, item.id)


def update_shopping_item(
    db: Session,
    household_id: uuid.UUID,
    item_id: uuid.UUID,
    payload: ShoppingListItemUpdate,
    *,
    commit: bool = True,
) -> ShoppingListItem:
    item = get_shopping_item_or_raise(db, household_id, item_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise ShoppingListValidationError(
            "At least one field is required",
            field="body",
            code="empty",
        )

    if item.source_type == ShoppingListSourceType.MEAL_PLAN_DERIVED:
        forbidden = MEAL_DRIVEN_IMMUTABLE_FIELDS.intersection(updates)
        if forbidden:
            field = sorted(forbidden)[0]
            raise ShoppingListValidationError(
                "Meal-driven quantities can only change via Shortfall reconciliation",
                field=field,
                code="derived_immutable",
            )

    if "unit" in updates and updates["unit"] is not None:
        food_item = get_food_item_or_raise(db, household_id, item.food_item_id)
        item.unit = _assert_unit(updates["unit"], food_item.canonical_unit)
    if "required_quantity" in updates and updates["required_quantity"] is not None:
        item.required_quantity = _as_decimal(updates["required_quantity"])
    if "manual_quantity" in updates:
        value = updates["manual_quantity"]
        item.manual_quantity = _as_decimal(value) if value is not None else None
    if "notes" in updates:
        notes = updates["notes"]
        if notes is None:
            item.notes = None
        else:
            cleaned = notes.strip()
            item.notes = cleaned or None
    if "checked" in updates and updates["checked"] is not None:
        item.checked = bool(updates["checked"])

    if commit:
        db.commit()
        db.refresh(item)
    else:
        db.flush()
    return get_shopping_item_or_raise(db, household_id, item.id)


def toggle_checked(
    db: Session,
    household_id: uuid.UUID,
    item_id: uuid.UUID,
    checked: bool,
    *,
    commit: bool = True,
) -> ShoppingListItem:
    return update_shopping_item(
        db,
        household_id,
        item_id,
        ShoppingListItemUpdate(checked=checked),
        commit=commit,
    )


def delete_shopping_item(
    db: Session,
    household_id: uuid.UUID,
    item_id: uuid.UUID,
    *,
    commit: bool = True,
) -> None:
    item = get_shopping_item_or_raise(db, household_id, item_id)
    if item.source_type != ShoppingListSourceType.MANUAL:
        raise ShoppingListValidationError(
            "Meal-driven items cannot be deleted; they clear when Shortfall is zero",
            field="source_type",
            code="derived_immutable",
        )
    db.delete(item)
    if commit:
        db.commit()
    else:
        db.flush()


def prefill_trip_items(
    db: Session,
    household_id: uuid.UUID,
) -> list[ShoppingListItem]:
    return list_shopping_items(db, household_id)
