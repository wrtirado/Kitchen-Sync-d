from datetime import date
from decimal import Decimal
import uuid

from sqlalchemy import func, select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import InventoryLot, InventoryTransaction, User
from app.services.categories import list_categories
from app.services.food_items import create_food_item
from app.services.household_seed import create_household
from app.services.locations import list_locations


def make_household_item(
    *,
    name: str | None = None,
    unit: str = "lb",
    category_name: str = "Produce",
):
    db = SessionLocal()
    household = create_household(db, f"Inv Home {uuid.uuid4()}")
    category = next(
        c for c in list_categories(db, household.id) if c.name == category_name
    )
    item = create_food_item(
        db,
        household.id,
        name=name or f"Item-{uuid.uuid4().hex[:8]}",
        category_id=category.id,
        canonical_unit=unit,
    )
    locations = list_locations(db, household.id)
    user = User(
        household_id=household.id,
        email=f"inv-{uuid.uuid4()}@example.com",
        password_hash=hash_password("test-password-123"),
        active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return db, household, item, locations, user


def add_lot(
    db,
    household_id,
    food_item_id,
    *,
    qty: str,
    unit_cost: str,
    canonical_unit: str = "lb",
    purchase_date: date | None = None,
    expiration_date: date | None = None,
    location_id=None,
) -> InventoryLot:
    qty_d = Decimal(qty)
    cost = qty_d * Decimal(unit_cost)
    lot = InventoryLot(
        household_id=household_id,
        food_item_id=food_item_id,
        grocery_trip_id=None,
        original_quantity=qty_d,
        remaining_quantity=qty_d,
        canonical_unit=canonical_unit,
        total_purchase_cost=cost,
        unit_cost=Decimal(unit_cost),
        purchase_date=purchase_date or date.today(),
        expiration_date=expiration_date,
        storage_location_id=location_id,
    )
    db.add(lot)
    db.commit()
    db.refresh(lot)
    return lot


def txn_count(db, *, food_item_id=None) -> int:
    stmt = select(func.count()).select_from(InventoryTransaction)
    if food_item_id is not None:
        stmt = stmt.where(InventoryTransaction.food_item_id == food_item_id)
    return int(db.scalar(stmt) or 0)
