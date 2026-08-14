from datetime import date, timedelta
from decimal import Decimal
import uuid

import pytest

from app.services.fifo import FifoResult, consume_inventory
from app.services.inventory_adjust import adjust_inventory
from app.services.inventory_errors import (
    InsufficientInventoryError,
    InventoryNotFoundError,
    InventoryValidationError,
)
from tests.inventory_helpers import add_lot, make_household_item


def test_fifo_result_shape() -> None:
    result = FifoResult(total_cost=Decimal("1.25"), lot_breakdown=())
    assert result.total_cost == Decimal("1.25")
    assert result.lot_breakdown == ()


def test_rejects_non_positive_quantity() -> None:
    db, household, item, _locations, _user = make_household_item()
    try:
        with pytest.raises(InventoryValidationError):
            consume_inventory(
                db, household.id, item.id, Decimal("0"), canonical_unit="lb"
            )
        with pytest.raises(InventoryValidationError):
            consume_inventory(
                db, household.id, item.id, Decimal("-1"), canonical_unit="lb"
            )
    finally:
        db.close()


def test_rejects_missing_item_and_unit_mismatch() -> None:
    db, household, item, _locations, _user = make_household_item(unit="lb")
    try:
        with pytest.raises(InventoryNotFoundError):
            consume_inventory(
                db, household.id, uuid.uuid4(), Decimal("1"), canonical_unit="lb"
            )
        add_lot(db, household.id, item.id, qty="2", unit_cost="3")
        with pytest.raises(InventoryValidationError):
            consume_inventory(
                db, household.id, item.id, Decimal("1"), canonical_unit="cup"
            )
    finally:
        db.close()


def test_fifo_one_lot_exact_and_partial() -> None:
    db, household, item, _locations, user = make_household_item()
    try:
        lot = add_lot(db, household.id, item.id, qty="5", unit_cost="2.00")
        planned = consume_inventory(
            db, household.id, item.id, Decimal("5"), canonical_unit="lb"
        )
        assert planned.total_cost == Decimal("10.00")
        assert len(planned.lot_breakdown) == 1
        assert planned.lot_breakdown[0].lot_id == lot.id

        result = adjust_inventory(
            db,
            household.id,
            user.id,
            item.id,
            Decimal("-2"),
            "Correction",
            None,
            "lb",
        )
        db.refresh(lot)
        assert lot.remaining_quantity == Decimal("3.0000")
        assert result["fifo_breakdown"][0].quantity_consumed == Decimal("2")
        assert result["fifo_breakdown"][0].cost_consumed == Decimal("4.00")
    finally:
        db.close()


def test_fifo_multi_lot_oldest_first() -> None:
    db, household, item, _locations, user = make_household_item()
    try:
        older = add_lot(
            db,
            household.id,
            item.id,
            qty="2",
            unit_cost="1.00",
            purchase_date=date.today() - timedelta(days=3),
        )
        newer = add_lot(
            db,
            household.id,
            item.id,
            qty="4",
            unit_cost="3.00",
            purchase_date=date.today() - timedelta(days=1),
        )
        result = adjust_inventory(
            db,
            household.id,
            user.id,
            item.id,
            Decimal("-3"),
            "Cooked",
            None,
            "lb",
        )
        db.refresh(older)
        db.refresh(newer)
        assert older.remaining_quantity == Decimal("0.0000")
        assert newer.remaining_quantity == Decimal("3.0000")
        assert result["fifo_breakdown"][0].lot_id == older.id
        assert result["fifo_breakdown"][1].lot_id == newer.id
        assert result["fifo_breakdown"][0].cost_consumed == Decimal("2.00")
        assert result["fifo_breakdown"][1].cost_consumed == Decimal("3.00")
    finally:
        db.close()


def test_fifo_insufficient_does_not_go_negative() -> None:
    db, household, item, _locations, user = make_household_item()
    try:
        lot = add_lot(db, household.id, item.id, qty="1", unit_cost="4")
        with pytest.raises(InsufficientInventoryError) as exc:
            consume_inventory(
                db, household.id, item.id, Decimal("5"), canonical_unit="lb"
            )
        assert exc.value.shortfall == Decimal("4")
        db.refresh(lot)
        assert lot.remaining_quantity == Decimal("1.0000")
        with pytest.raises(InsufficientInventoryError):
            adjust_inventory(
                db,
                household.id,
                user.id,
                item.id,
                Decimal("-5"),
                "Correction",
                None,
                "lb",
            )
        db.refresh(lot)
        assert lot.remaining_quantity == Decimal("1.0000")
    finally:
        db.close()
