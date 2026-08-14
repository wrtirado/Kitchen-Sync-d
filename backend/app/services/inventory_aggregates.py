"""Derived inventory aggregates. Never persist Actual/Allocated/Available."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import FoodCategory, FoodItem, InventoryLot, StorageLocation


ZERO = Decimal("0")


@dataclass(frozen=True, slots=True)
class InventoryLocationRef:
    id: uuid.UUID
    name: str


@dataclass(slots=True)
class InventoryAggregate:
    food_item_id: uuid.UUID
    name: str
    category_id: uuid.UUID
    category_name: str
    canonical_unit: str
    actual: Decimal
    allocated: Decimal
    available: Decimal
    shortfall: Decimal
    value: Decimal
    locations: list[InventoryLocationRef] = field(default_factory=list)
    last_purchase_date: date | None = None


def get_allocated_quantity(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
) -> Decimal:
    """Phase 6 will replace this stub. Always zero this phase."""
    _ = (db, household_id, food_item_id)
    return ZERO


def _as_decimal(value: object | None) -> Decimal:
    if value is None:
        return ZERO
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _with_allocation(row: InventoryAggregate, allocated: Decimal) -> InventoryAggregate:
    available = row.actual - allocated
    if available < 0:
        available = ZERO
    shortfall = allocated - row.actual
    if shortfall < 0:
        shortfall = ZERO
    row.allocated = allocated
    row.available = available
    row.shortfall = shortfall
    return row


def _empty_aggregate(item: FoodItem, category_name: str) -> InventoryAggregate:
    return InventoryAggregate(
        food_item_id=item.id,
        name=item.name,
        category_id=item.category_id,
        category_name=category_name,
        canonical_unit=item.canonical_unit,
        actual=ZERO,
        allocated=ZERO,
        available=ZERO,
        shortfall=ZERO,
        value=ZERO,
        locations=[],
        last_purchase_date=None,
    )


def _location_map(
    db: Session,
    household_id: uuid.UUID,
    food_item_ids: list[uuid.UUID] | None = None,
    *,
    storage_location_id: uuid.UUID | None = None,
) -> dict[uuid.UUID, list[InventoryLocationRef]]:
    statement = (
        select(
            InventoryLot.food_item_id,
            StorageLocation.id,
            StorageLocation.name,
        )
        .join(
            StorageLocation,
            StorageLocation.id == InventoryLot.storage_location_id,
        )
        .where(
            InventoryLot.household_id == household_id,
            InventoryLot.remaining_quantity > 0,
            InventoryLot.storage_location_id.is_not(None),
        )
        .distinct()
        .order_by(StorageLocation.name.asc())
    )
    if food_item_ids is not None:
        if not food_item_ids:
            return {}
        statement = statement.where(InventoryLot.food_item_id.in_(food_item_ids))
    if storage_location_id is not None:
        statement = statement.where(
            InventoryLot.storage_location_id == storage_location_id
        )

    grouped: dict[uuid.UUID, list[InventoryLocationRef]] = {}
    seen: dict[uuid.UUID, set[uuid.UUID]] = {}
    for food_item_id, location_id, location_name in db.execute(statement):
        if food_item_id not in grouped:
            grouped[food_item_id] = []
            seen[food_item_id] = set()
        if location_id in seen[food_item_id]:
            continue
        seen[food_item_id].add(location_id)
        grouped[food_item_id].append(
            InventoryLocationRef(id=location_id, name=location_name)
        )
    return grouped


def list_aggregates(
    db: Session,
    household_id: uuid.UUID,
    *,
    sort: str = "name",
    storage_location_id: uuid.UUID | None = None,
) -> list[InventoryAggregate]:
    statement = (
        select(
            InventoryLot.food_item_id,
            FoodItem.name,
            FoodItem.category_id,
            FoodCategory.name,
            FoodItem.canonical_unit,
            func.sum(InventoryLot.remaining_quantity),
            func.sum(InventoryLot.remaining_quantity * InventoryLot.unit_cost),
            func.max(InventoryLot.purchase_date),
        )
        .join(FoodItem, FoodItem.id == InventoryLot.food_item_id)
        .join(FoodCategory, FoodCategory.id == FoodItem.category_id)
        .where(
            InventoryLot.household_id == household_id,
            InventoryLot.remaining_quantity > 0,
        )
        .group_by(
            InventoryLot.food_item_id,
            FoodItem.name,
            FoodItem.category_id,
            FoodCategory.name,
            FoodItem.canonical_unit,
        )
    )
    if storage_location_id is not None:
        statement = statement.where(
            InventoryLot.storage_location_id == storage_location_id
        )

    rows: list[InventoryAggregate] = []
    for (
        food_item_id,
        name,
        category_id,
        category_name,
        canonical_unit,
        actual_sum,
        value_sum,
        last_purchase,
    ) in db.execute(statement):
        actual = _as_decimal(actual_sum)
        value = _as_decimal(value_sum)
        allocated = get_allocated_quantity(db, household_id, food_item_id)
        row = InventoryAggregate(
            food_item_id=food_item_id,
            name=name,
            category_id=category_id,
            category_name=category_name,
            canonical_unit=canonical_unit,
            actual=actual,
            allocated=ZERO,
            available=ZERO,
            shortfall=ZERO,
            value=value,
            last_purchase_date=last_purchase,
        )
        rows.append(_with_allocation(row, allocated))

    locations = _location_map(
        db,
        household_id,
        [row.food_item_id for row in rows],
        storage_location_id=storage_location_id,
    )
    for row in rows:
        row.locations = locations.get(row.food_item_id, [])

    reverse = sort.startswith("-")
    key = sort.lstrip("-")
    sort_keys = {
        "name": lambda r: r.name.lower(),
        "actual": lambda r: r.actual,
        "value": lambda r: r.value,
        "last_purchase_date": lambda r: r.last_purchase_date or date.min,
    }
    rows.sort(key=lambda r: r.name.lower())
    rows.sort(key=sort_keys.get(key, sort_keys["name"]), reverse=reverse)
    return rows


def get_aggregate(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
) -> InventoryAggregate:
    from app.services.food_items import get_food_item_or_raise
    from app.services.categories import get_category

    item = get_food_item_or_raise(db, household_id, food_item_id)
    category = get_category(db, household_id, item.category_id)
    category_name = category.name if category is not None else ""

    statement = select(
        func.sum(InventoryLot.remaining_quantity),
        func.sum(InventoryLot.remaining_quantity * InventoryLot.unit_cost),
        func.max(InventoryLot.purchase_date),
    ).where(
        InventoryLot.household_id == household_id,
        InventoryLot.food_item_id == food_item_id,
        InventoryLot.remaining_quantity > 0,
    )
    actual_sum, value_sum, last_purchase = db.execute(statement).one()
    actual = _as_decimal(actual_sum)
    value = _as_decimal(value_sum)
    allocated = get_allocated_quantity(db, household_id, food_item_id)
    row = InventoryAggregate(
        food_item_id=item.id,
        name=item.name,
        category_id=item.category_id,
        category_name=category_name,
        canonical_unit=item.canonical_unit,
        actual=actual,
        allocated=ZERO,
        available=ZERO,
        shortfall=ZERO,
        value=value,
        last_purchase_date=last_purchase,
    )
    row = _with_allocation(row, allocated)
    row.locations = _location_map(db, household_id, [food_item_id]).get(
        food_item_id, []
    )
    if actual == ZERO and value == ZERO and last_purchase is None:
        empty = _empty_aggregate(item, category_name)
        empty.allocated = allocated
        return _with_allocation(empty, allocated)
    return row
