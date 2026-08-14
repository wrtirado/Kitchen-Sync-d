from datetime import date
from decimal import Decimal

from tests.shopping_helpers import (
    client,
    plan_recipe,
    produce_item,
    qty,
    recipe_with,
    seed_headers,
    shopping_items,
)


def test_partial_and_full_purchase_update_list() -> None:
    headers = seed_headers()
    item_id = produce_item(headers)
    recipe_id = recipe_with(headers, item_id, qty="2", unit="lb")
    plan_recipe(headers, recipe_id)
    derived = next(
        row
        for row in shopping_items(headers)
        if row["food_item_id"] == item_id and row["source_type"] == "MEAL_PLAN_DERIVED"
    )
    assert qty(derived["required_quantity"]) == Decimal("2.0000")

    partial = client.post(
        "/grocery-trips",
        headers=headers,
        json={
            "store": "Partial Mart",
            "purchase_date": date.today().isoformat(),
            "purchase_lines": [
                {
                    "food_item_id": item_id,
                    "actual_qty": "1",
                    "actual_total_price": "3.00",
                    "quantity_unit": "lb",
                }
            ],
        },
    )
    assert partial.status_code == 201
    after_partial = next(
        row
        for row in shopping_items(headers)
        if row["food_item_id"] == item_id and row["source_type"] == "MEAL_PLAN_DERIVED"
    )
    assert qty(after_partial["required_quantity"]) == Decimal("1.0000")
    inventory = client.get(f"/inventory/{item_id}", headers=headers)
    assert qty(inventory.json()["actual"]) == Decimal("1.0000")
    assert qty(inventory.json()["shortfall"]) == Decimal("1.0000")

    full = client.post(
        "/grocery-trips",
        headers=headers,
        json={
            "store": "Full Mart",
            "purchase_date": date.today().isoformat(),
            "purchase_lines": [
                {
                    "food_item_id": item_id,
                    "actual_qty": "1",
                    "actual_total_price": "3.00",
                    "quantity_unit": "lb",
                }
            ],
        },
    )
    assert full.status_code == 201
    remaining = [
        row
        for row in shopping_items(headers)
        if row["food_item_id"] == item_id and row["source_type"] == "MEAL_PLAN_DERIVED"
    ]
    assert remaining == []
    inventory_full = client.get(f"/inventory/{item_id}", headers=headers)
    assert qty(inventory_full.json()["shortfall"]) == Decimal("0")
