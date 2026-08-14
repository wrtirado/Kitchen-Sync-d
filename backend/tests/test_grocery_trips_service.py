from datetime import date
from decimal import Decimal
import uuid

import pytest
from pydantic import ValidationError

from app.db.session import SessionLocal
from app.models import GroceryTrip, InventoryLot
from app.schemas.grocery_trip import (
    GroceryTripCreate,
    InlineFoodItemCreate,
    PurchaseLineCreate,
    normalize_trip_create,
)
from app.services.categories import list_categories
from app.services.food_items import create_food_item
from app.services.grocery_trips import record_grocery_trip
from app.services.household_seed import create_household
from app.core.security import hash_password
from app.models import User
from sqlalchemy import select


def test_schema_rejects_zero_and_missing_identity() -> None:
    with pytest.raises(ValidationError):
        PurchaseLineCreate(
            food_item_id=uuid.uuid4(),
            actual_qty=Decimal("0"),
            actual_total_price=Decimal("1"),
        )
    with pytest.raises(ValidationError):
        PurchaseLineCreate(
            actual_qty=Decimal("1"),
            actual_total_price=Decimal("1"),
        )
    with pytest.raises(ValidationError):
        PurchaseLineCreate(
            food_item_id=uuid.uuid4(),
            inline_food_item=InlineFoodItemCreate(
                name="X",
                category_id=uuid.uuid4(),
                canonical_unit="lb",
            ),
            actual_qty=Decimal("1"),
            actual_total_price=Decimal("1"),
        )


def test_normalize_drops_stub_rows() -> None:
    item_id = uuid.uuid4()
    payload = GroceryTripCreate(
        store="  HEB  ",
        purchase_date=date.today(),
        notes="  ",
        prefill_source="shopping_list",
        purchase_lines=[
            PurchaseLineCreate(),
            PurchaseLineCreate(
                food_item_id=item_id,
                actual_qty=Decimal("2"),
                actual_total_price=Decimal("4"),
            ),
        ],
    )
    command = normalize_trip_create(payload)
    assert command.store == "HEB"
    assert command.notes is None
    assert command.prefill_source == "shopping_list"
    assert len(command.purchase_lines) == 1


def test_record_grocery_trip_service_creates_n_lots() -> None:
    db = SessionLocal()
    try:
        household = create_household(db, f"Trip Svc {uuid.uuid4()}")
        category = next(c for c in list_categories(db, household.id) if c.name == "Produce")
        item = create_food_item(
            db,
            household.id,
            name=f"Svc-{uuid.uuid4().hex[:6]}",
            category_id=category.id,
            canonical_unit="lb",
        )
        user = User(
            household_id=household.id,
            email=f"trip-svc-{uuid.uuid4()}@example.com",
            password_hash=hash_password("test-password-123"),
            active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        from app.schemas.grocery_trip import GroceryTripCommand, PurchaseLineCommand

        command = GroceryTripCommand(
            store="Market",
            purchase_date=date.today(),
            notes=None,
            purchase_lines=(
                PurchaseLineCommand(
                    food_item_id=item.id,
                    inline_food_item=None,
                    actual_qty=Decimal("2"),
                    actual_total_price=Decimal("5"),
                    quantity_unit="lb",
                    storage_location_id=None,
                    expiration_date=None,
                ),
            ),
        )
        trip = record_grocery_trip(db, household.id, user.id, command)
        lots = list(db.scalars(select(InventoryLot).where(InventoryLot.grocery_trip_id == trip.id)))
        assert len(lots) == 1
        assert lots[0].unit_cost == Decimal("5") / Decimal("2")
        assert db.get(GroceryTrip, trip.id) is not None
    finally:
        db.close()


def test_missing_food_item_raises() -> None:
    db = SessionLocal()
    try:
        household = create_household(db, f"Trip Miss {uuid.uuid4()}")
        user = User(
            household_id=household.id,
            email=f"trip-miss-{uuid.uuid4()}@example.com",
            password_hash=hash_password("test-password-123"),
            active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        from app.schemas.grocery_trip import GroceryTripCommand, PurchaseLineCommand

        command = GroceryTripCommand(
            store="X",
            purchase_date=date.today(),
            notes=None,
            purchase_lines=(
                PurchaseLineCommand(
                    food_item_id=uuid.uuid4(),
                    inline_food_item=None,
                    actual_qty=Decimal("1"),
                    actual_total_price=Decimal("1"),
                    quantity_unit=None,
                    storage_location_id=None,
                    expiration_date=None,
                ),
            ),
        )
        with pytest.raises(Exception):
            record_grocery_trip(db, household.id, user.id, command)
    finally:
        db.close()
