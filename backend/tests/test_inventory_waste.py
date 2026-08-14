from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.schemas.inventory import InventoryWasteCreate, WasteReason
from app.services.inventory_errors import InsufficientInventoryError
from app.services.inventory_waste import record_waste
from tests.inventory_helpers import add_lot, make_household_item, txn_count


def test_waste_schema_requires_positive_qty_and_reason() -> None:
    with pytest.raises(ValidationError):
        InventoryWasteCreate(
            food_item_id=__import__("uuid").uuid4(),
            quantity=Decimal("0"),
            canonical_unit="lb",
            reason=WasteReason.SPOILED,
        )
    ok = InventoryWasteCreate(
        food_item_id=__import__("uuid").uuid4(),
        quantity=Decimal("1"),
        canonical_unit="lb",
        reason=WasteReason.GIVEAWAY,
    )
    assert ok.reason == WasteReason.GIVEAWAY


def test_waste_fifo_cost_and_reasons() -> None:
    db, household, item, _locations, user = make_household_item()
    try:
        older = add_lot(
            db,
            household.id,
            item.id,
            qty="2",
            unit_cost="4.00",
            purchase_date=date(2026, 1, 1),
        )
        newer = add_lot(
            db,
            household.id,
            item.id,
            qty="5",
            unit_cost="1.00",
            purchase_date=date(2026, 2, 1),
        )
        result = record_waste(
            db,
            household.id,
            user.id,
            item.id,
            Decimal("3"),
            "Spoiled",
            "left out",
            "lb",
        )
        db.refresh(older)
        db.refresh(newer)
        assert older.remaining_quantity == Decimal("0.0000")
        assert newer.remaining_quantity == Decimal("4.0000")
        assert result["cost_wasted"] == Decimal("9.00")
        assert result["reason"].value == "Spoiled"
        assert txn_count(db, food_item_id=item.id) == 2

        giveaway = record_waste(
            db,
            household.id,
            user.id,
            item.id,
            Decimal("1"),
            "Giveaway",
            None,
            "lb",
        )
        assert giveaway["reason"].value == "Giveaway"
        assert giveaway["actual"] == Decimal("3.0000")
    finally:
        db.close()


def test_waste_insufficient_and_never_negative() -> None:
    db, household, item, _locations, user = make_household_item()
    try:
        lot = add_lot(db, household.id, item.id, qty="1", unit_cost="2")
        with pytest.raises(InsufficientInventoryError):
            record_waste(
                db,
                household.id,
                user.id,
                item.id,
                Decimal("4"),
                "Discarded",
                None,
                "lb",
            )
        db.refresh(lot)
        assert lot.remaining_quantity == Decimal("1.0000")
    finally:
        db.close()
