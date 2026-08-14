from datetime import date
from decimal import Decimal
import uuid

import pytest

from app.services.inventory_errors import InventoryValidationError
from app.services.inventory_lots import create_purchase_lot
from tests.inventory_helpers import make_household_item


def test_create_purchase_lot_computes_unit_cost() -> None:
    db, household, item, locations, user = make_household_item()
    try:
        lot = create_purchase_lot(
            db,
            household.id,
            user.id,
            food_item_id=item.id,
            original_quantity=Decimal("4"),
            total_purchase_cost=Decimal("10"),
            canonical_unit="lb",
            purchase_date=date(2026, 8, 1),
            expiration_date=date(2026, 8, 20),
            storage_location_id=locations[0].id,
            store="Costco",
            notes="bulk",
        )
        assert lot.grocery_trip_id is None
        assert lot.remaining_quantity == Decimal("4")
        assert lot.original_quantity == Decimal("4")
        assert lot.unit_cost == Decimal("2.5")
        assert lot.canonical_unit == "lb"
        assert lot.storage_location_id == locations[0].id
    finally:
        db.close()


def test_create_purchase_lot_validates_qty_cost_unit_location_dates() -> None:
    db, household, item, _locations, user = make_household_item(unit="lb")
    try:
        with pytest.raises(InventoryValidationError):
            create_purchase_lot(
                db,
                household.id,
                user.id,
                food_item_id=item.id,
                original_quantity=Decimal("0"),
                total_purchase_cost=Decimal("1"),
                canonical_unit="lb",
                purchase_date=date.today(),
            )
        with pytest.raises(InventoryValidationError):
            create_purchase_lot(
                db,
                household.id,
                user.id,
                food_item_id=item.id,
                original_quantity=Decimal("1"),
                total_purchase_cost=Decimal("-1"),
                canonical_unit="lb",
                purchase_date=date.today(),
            )
        with pytest.raises(InventoryValidationError):
            create_purchase_lot(
                db,
                household.id,
                user.id,
                food_item_id=item.id,
                original_quantity=Decimal("1"),
                total_purchase_cost=Decimal("1"),
                canonical_unit="cup",
                purchase_date=date.today(),
            )
        with pytest.raises(InventoryValidationError):
            create_purchase_lot(
                db,
                household.id,
                user.id,
                food_item_id=item.id,
                original_quantity=Decimal("1"),
                total_purchase_cost=Decimal("1"),
                canonical_unit="lb",
                purchase_date=date.today(),
                storage_location_id=uuid.uuid4(),
            )
        with pytest.raises(InventoryValidationError):
            create_purchase_lot(
                db,
                household.id,
                user.id,
                food_item_id=item.id,
                original_quantity=Decimal("1"),
                total_purchase_cost=Decimal("1"),
                canonical_unit="lb",
                purchase_date=date(2026, 8, 10),
                expiration_date=date(2026, 8, 1),
            )
    finally:
        db.close()
