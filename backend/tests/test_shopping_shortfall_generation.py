from decimal import Decimal

from tests.shopping_helpers import (
    plan_recipe,
    produce_item,
    qty,
    recipe_with,
    seed_headers,
    shopping_items,
)


def test_shortfall_creates_derived_shopping_line() -> None:
    headers = seed_headers()
    item_id = produce_item(headers)
    recipe_id = recipe_with(headers, item_id, qty="2", unit="lb")
    plan_recipe(headers, recipe_id)
    rows = [
        row
        for row in shopping_items(headers)
        if row["food_item_id"] == item_id and row["source_type"] == "MEAL_PLAN_DERIVED"
    ]
    assert len(rows) == 1
    assert qty(rows[0]["required_quantity"]) == Decimal("2.0000")
    assert rows[0]["unit"] == "lb"
    again = [
        row
        for row in shopping_items(headers)
        if row["food_item_id"] == item_id and row["source_type"] == "MEAL_PLAN_DERIVED"
    ]
    assert len(again) == 1
    assert again[0]["id"] == rows[0]["id"]
