from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.models import InventoryTransaction
from app.schemas.dashboard import DashboardPeriod, MetricLabel
from app.services.dashboard import get_dashboard, resolve_windows
from app.services.inventory_lots import create_purchase_lot
from app.services.inventory_waste import record_waste
from tests.cook_helpers import make_cook_graph
from tests.inventory_helpers import add_lot, make_household_item
from tests.shopping_helpers import isolated_headers, produce_item, recipe_with, plan_recipe
from tests.cook_helpers import client, stock_lot


def test_period_windows_month_and_week() -> None:
    today = date(2026, 8, 14)
    current = resolve_windows(DashboardPeriod.CURRENT, today=today)
    assert current.month_start == date(2026, 8, 1)
    assert current.month_end == date(2026, 8, 31)
    assert current.week_start == date(2026, 8, 10)
    assert current.week_end == date(2026, 8, 16)

    last_month = resolve_windows(DashboardPeriod.LAST_MONTH, today=today)
    assert last_month.month_start == date(2026, 7, 1)
    assert last_month.month_end == date(2026, 7, 31)
    assert last_month.week_start == current.week_start

    last_week = resolve_windows(DashboardPeriod.LAST_WEEK, today=today)
    assert last_week.week_start == date(2026, 8, 3)
    assert last_week.week_end == date(2026, 8, 9)
    assert last_week.month_start == current.month_start


def test_inventory_value_and_purchases_from_lots() -> None:
    db, household, item, _locations, user = make_household_item()
    try:
        create_purchase_lot(
            db,
            household.id,
            user.id,
            food_item_id=item.id,
            original_quantity=Decimal("2"),
            total_purchase_cost=Decimal("4"),
            canonical_unit="lb",
            purchase_date=date(2026, 8, 1),
        )
        create_purchase_lot(
            db,
            household.id,
            user.id,
            food_item_id=item.id,
            original_quantity=Decimal("3"),
            total_purchase_cost=Decimal("9"),
            canonical_unit="lb",
            purchase_date=date(2026, 8, 2),
        )
        dash = get_dashboard(db, household.id, today=date(2026, 8, 14))
        assert dash.inventory_value.value == Decimal("13")
        assert dash.inventory_value.label == MetricLabel.ACTUAL
        assert dash.purchases.value == Decimal("13")
        assert dash.purchases.label == MetricLabel.ACTUAL
        assert dash.consumed.value == Decimal("0")
        assert dash.waste.value == Decimal("0")
    finally:
        db.close()


def test_purchases_period_filter_excludes_other_month() -> None:
    db, household, item, _locations, user = make_household_item()
    try:
        lot = add_lot(
            db,
            household.id,
            item.id,
            qty="2",
            unit_cost="2",
            purchase_date=date(2026, 7, 15),
        )
        db.add(
            InventoryTransaction(
                household_id=household.id,
                food_item_id=item.id,
                inventory_lot_id=lot.id,
                transaction_type="purchase",
                quantity_delta=Decimal("2"),
                cost_delta=Decimal("4"),
                source_type="manual",
                source_id=None,
                created_by=user.id,
                created_at=datetime(2026, 7, 15, tzinfo=timezone.utc),
            )
        )
        db.commit()
        current = get_dashboard(db, household.id, today=date(2026, 8, 14))
        last = get_dashboard(
            db,
            household.id,
            period=DashboardPeriod.LAST_MONTH,
            today=date(2026, 8, 14),
        )
        assert current.purchases.value == Decimal("0")
        assert last.purchases.value == Decimal("4")
        assert current.inventory_value.value == last.inventory_value.value
    finally:
        db.close()


def test_waste_and_zero_inventory() -> None:
    db, household, item, _locations, user = make_household_item()
    try:
        create_purchase_lot(
            db,
            household.id,
            user.id,
            food_item_id=item.id,
            original_quantity=Decimal("2"),
            total_purchase_cost=Decimal("6"),
            canonical_unit="lb",
            purchase_date=date(2026, 8, 1),
        )
        record_waste(
            db,
            household.id,
            user.id,
            item.id,
            Decimal("2"),
            "Spoiled",
            None,
            "lb",
        )
        dash = get_dashboard(db, household.id, today=date(2026, 8, 14))
        assert dash.waste.value == Decimal("6")
        assert dash.waste.label == MetricLabel.ACTUAL
        assert dash.inventory_value.value == Decimal("0")
    finally:
        db.close()


def test_consumed_from_cook_issue() -> None:
    db, household, user, onion, instance = make_cook_graph(
        onion_qty="2", onion_stock="4", onion_cost="8"
    )
    try:
        from app.services.cook_meal import cook_meal

        cook_meal(db, household.id, instance.id, user.id, None)
        dash = get_dashboard(db, household.id)
        assert dash.consumed.value == Decimal("4")
        assert dash.consumed.label == MetricLabel.ACTUAL
        assert dash.inventory_value.value == Decimal("4")
        assert dash.planned_meals.value == 0
    finally:
        db.close()


def test_planned_cost_stocked_partial_and_unresolved() -> None:
    headers = isolated_headers()
    onion = produce_item(headers)
    stock_lot(headers, onion, qty="2", cost="4")
    recipe_id = recipe_with(headers, onion, qty="5", unit="lb")
    plan_recipe(headers, recipe_id)

    listed = client.get("/inventory", headers=headers).json()["items"]
    row = next(r for r in listed if r["food_item_id"] == onion)
    assert Decimal(row["shortfall"]) == Decimal("3")

    body = client.get("/dashboard", headers=headers).json()
    assert body["planned_meal_cost"]["label"] == "Estimated"
    assert Decimal(body["planned_meal_cost"]["value"]) == Decimal("4")
    assert Decimal(body["planned_meal_cost"]["breakdown"]["unresolved_shortfall_qty"]) == Decimal("3")
    assert Decimal(body["additional_shopping"]["quantity"]) == Decimal("3")
    assert body["additional_shopping"]["cash_label"] == "Estimated"
    assert body["planned_meals"]["value"] == 1


def test_expiring_soon_threshold() -> None:
    db, household, item, _locations, user = make_household_item()
    try:
        add_lot(
            db,
            household.id,
            item.id,
            qty="1",
            unit_cost="2",
            expiration_date=date.today() + timedelta(days=2),
        )
        add_lot(
            db,
            household.id,
            item.id,
            qty="1",
            unit_cost="2",
            expiration_date=date.today() + timedelta(days=30),
        )
        dash = get_dashboard(db, household.id)
        assert dash.expiring_soon.value == 1
        assert dash.expiring_soon.lots[0].food_item_id == item.id
    finally:
        db.close()
