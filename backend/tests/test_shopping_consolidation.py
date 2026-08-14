from decimal import Decimal

from tests.shopping_helpers import (
    plan_recipe,
    produce_item,
    qty,
    recipe_with,
    seed_headers,
    shopping_items,
)


def test_duplicate_meal_driven_items_consolidate() -> None:
    headers = seed_headers()
    item_id = produce_item(headers)
    first = recipe_with(headers, item_id, qty="1", unit="lb")
    second = recipe_with(headers, item_id, qty="3", unit="lb")
    plan_recipe(headers, first, meal_type="LUNCH")
    plan_recipe(headers, second, meal_type="DINNER")
    rows = [
        row
        for row in shopping_items(headers)
        if row["food_item_id"] == item_id and row["source_type"] == "MEAL_PLAN_DERIVED"
    ]
    assert len(rows) == 1
    assert qty(rows[0]["required_quantity"]) == Decimal("4.0000")
    listed = shopping_items(headers)
    same = [
        row
        for row in listed
        if row["food_item_id"] == item_id and row["source_type"] == "MEAL_PLAN_DERIVED"
    ]
    assert len(same) == 1
