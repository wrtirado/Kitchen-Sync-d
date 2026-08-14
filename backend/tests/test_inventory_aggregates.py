from datetime import date, timedelta
from decimal import Decimal

from app.services.inventory_aggregates import (
    get_aggregate,
    get_allocated_quantity,
    list_aggregates,
)
from tests.inventory_helpers import add_lot, make_household_item


def test_allocated_without_plans_is_decimal_zero() -> None:
    db, household, item, _locations, _user = make_household_item()
    try:
        allocated = get_allocated_quantity(db, household.id, item.id)
        assert allocated == Decimal("0")
        assert isinstance(allocated, Decimal)
        assert not isinstance(allocated, float)
    finally:
        db.close()


def test_empty_inventory_is_zero() -> None:
    db, household, item, _locations, _user = make_household_item()
    try:
        row = get_aggregate(db, household.id, item.id)
        assert row.actual == Decimal("0")
        assert row.value == Decimal("0")
        assert row.available == Decimal("0")
        assert row.shortfall == Decimal("0")
        assert list_aggregates(db, household.id) == []
    finally:
        db.close()


def test_sum_value_locations_and_clamp() -> None:
    db, household, item, locations, _user = make_household_item()
    try:
        loc_a = locations[0]
        loc_b = locations[1] if len(locations) > 1 else locations[0]
        add_lot(
            db,
            household.id,
            item.id,
            qty="2",
            unit_cost="1.50",
            location_id=loc_a.id,
        )
        add_lot(
            db,
            household.id,
            item.id,
            qty="3",
            unit_cost="2.00",
            location_id=loc_b.id,
        )
        depleted = add_lot(
            db,
            household.id,
            item.id,
            qty="4",
            unit_cost="9.00",
            location_id=loc_a.id,
        )
        depleted.remaining_quantity = Decimal("0")
        db.commit()

        row = get_aggregate(db, household.id, item.id)
        assert row.actual == Decimal("5.0000")
        assert row.value == Decimal("9.0000")
        assert row.available == Decimal("5.0000")
        assert row.shortfall == Decimal("0")
        assert isinstance(row.value, Decimal)
        names = {loc.name for loc in row.locations}
        assert loc_a.name in names
        listed = list_aggregates(db, household.id)
        assert listed[0].food_item_id == item.id

        filtered = list_aggregates(
            db, household.id, storage_location_id=loc_a.id
        )
        assert filtered[0].actual == Decimal("2.0000")
    finally:
        db.close()


def test_expired_lots_still_count_toward_actual() -> None:
    db, household, item, _locations, _user = make_household_item()
    try:
        add_lot(
            db,
            household.id,
            item.id,
            qty="2",
            unit_cost="1",
            expiration_date=date.today() - timedelta(days=2),
        )
        row = get_aggregate(db, household.id, item.id)
        assert row.actual == Decimal("2.0000")
        assert row.value == Decimal("2.0000")
    finally:
        db.close()
