from datetime import date
from decimal import Decimal

from tests.cook_helpers import (
    client,
    isolated_headers,
    plan_recipe,
    produce_item,
    recipe_with,
    stock_lot,
)


def test_week_budget_planned_cook_cancel_and_target() -> None:
    headers = isolated_headers()
    onion = produce_item(headers, unit="lb")
    stock_lot(headers, onion, qty="10", cost="40", unit="lb")
    recipe_id = recipe_with(headers, onion, qty="1", unit="lb")

    set_budget = client.patch(
        "/household/budget",
        headers=headers,
        json={"weekly_food_budget": "270"},
    )
    assert set_budget.status_code == 200

    week = date.today().isoformat()
    empty = client.get("/meal-plan", headers=headers, params={"week": week})
    assert empty.status_code == 200
    budget = empty.json()["budget"]
    assert Decimal(budget["weekly_budget"]) == Decimal("270")
    assert Decimal(budget["spent"]) == Decimal("0")
    assert Decimal(budget["remaining"]) == Decimal("270")
    assert budget["remaining_meals"] == 28
    assert Decimal(budget["target_per_meal"]) == Decimal("9.6429")
    assert budget["unpriced_meal_count"] == 0

    instance_id = plan_recipe(headers, recipe_id)
    planned = client.get("/meal-plan", headers=headers, params={"week": week})
    budget = planned.json()["budget"]
    dinners = planned.json()["days"][0]["meals"]["DINNER"]
    card = next(row for row in dinners if row["id"] == instance_id)
    assert Decimal(card["estimated_cost"]) == Decimal("4")
    assert card["actual_cost"] is None
    assert Decimal(budget["spent"]) == Decimal("4")
    assert Decimal(budget["remaining"]) == Decimal("266")
    assert budget["remaining_meals"] == 27
    assert Decimal(budget["target_per_meal"]) == Decimal("9.8519")

    extra = client.post(
        "/meal-plan/instances",
        headers=headers,
        json={
            "recipe_id": recipe_id,
            "planned_date": week,
            "meal_type": "DINNER",
        },
    )
    assert extra.status_code == 201
    doubled = client.get("/meal-plan", headers=headers, params={"week": week})
    assert doubled.json()["budget"]["remaining_meals"] == 27
    assert Decimal(doubled.json()["budget"]["spent"]) == Decimal("8")

    cooked = client.post(
        f"/meal-plan/instances/{instance_id}/cook",
        headers=headers,
        json={"ingredients": [{"food_item_id": onion, "quantity": "1", "unit": "lb"}]},
    )
    assert cooked.status_code == 200
    assert Decimal(cooked.json()["total_actual_cost"]) == Decimal("4")
    after_cook = client.get("/meal-plan", headers=headers, params={"week": week})
    cooked_card = next(
        row
        for row in after_cook.json()["days"][0]["meals"]["DINNER"]
        if row["id"] == instance_id
    )
    assert Decimal(cooked_card["actual_cost"]) == Decimal("4")
    assert Decimal(after_cook.json()["budget"]["spent"]) == Decimal("8")

    extra_id = extra.json()["id"]
    cancelled = client.delete(f"/meal-plan/instances/{extra_id}", headers=headers)
    assert cancelled.status_code == 200
    after_cancel = client.get("/meal-plan", headers=headers, params={"week": week})
    assert Decimal(after_cancel.json()["budget"]["spent"]) == Decimal("4")
    assert after_cancel.json()["budget"]["remaining_meals"] == 27


def test_unpriced_meal_increments_counter_without_fake_spend() -> None:
    headers = isolated_headers()
    onion = produce_item(headers, unit="lb")
    recipe_id = recipe_with(headers, onion, qty="1", unit="lb")
    client.patch(
        "/household/budget",
        headers=headers,
        json={"weekly_food_budget": "100"},
    )
    plan_recipe(headers, recipe_id)
    week = client.get(
        "/meal-plan",
        headers=headers,
        params={"week": date.today().isoformat()},
    )
    budget = week.json()["budget"]
    assert Decimal(budget["spent"]) == Decimal("0")
    assert budget["unpriced_meal_count"] == 1
    assert Decimal(budget["remaining"]) == Decimal("100")
