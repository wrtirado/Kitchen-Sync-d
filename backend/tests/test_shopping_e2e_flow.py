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


def test_plan_list_manual_prefill_submit_reconcile() -> None:
    headers = seed_headers()
    onion_id = produce_item(headers)
    garlic_id = produce_item(headers, unit="oz")
    recipe_id = recipe_with(headers, onion_id, qty="2", unit="lb")
    plan_recipe(headers, recipe_id)

    listed = shopping_items(headers)
    derived = next(row for row in listed if row["food_item_id"] == onion_id)
    assert qty(derived["required_quantity"]) == Decimal("2.0000")

    manual = client.post(
        "/shopping-list/manual-items",
        headers=headers,
        json={
            "food_item_id": garlic_id,
            "required_quantity": "4",
            "unit": "oz",
        },
    )
    assert manual.status_code == 201

    prefill = client.get("/shopping-list/prefill-trip", headers=headers)
    assert prefill.status_code == 200
    onion_prefill = next(
        row for row in prefill.json()["items"] if row["food_item_id"] == onion_id
    )
    assert qty(onion_prefill["planned_qty"]) == Decimal("2.0000")

    trip = client.post(
        "/grocery-trips",
        headers=headers,
        json={
            "store": "E2E Mart",
            "purchase_date": date.today().isoformat(),
            "prefill_source": "shopping_list",
            "purchase_lines": [
                {
                    "food_item_id": onion_id,
                    "actual_qty": "2",
                    "actual_total_price": "6.00",
                    "quantity_unit": "lb",
                }
            ],
        },
    )
    assert trip.status_code == 201
    assert len(trip.json()["lots"]) == 1
    assert qty(trip.json()["lots"][0]["original_quantity"]) == Decimal("2.0000")

    inventory = client.get(f"/inventory/{onion_id}", headers=headers)
    assert qty(inventory.json()["actual"]) == Decimal("2.0000")
    assert qty(inventory.json()["shortfall"]) == Decimal("0")

    after = shopping_items(headers)
    assert all(
        not (
            row["food_item_id"] == onion_id
            and row["source_type"] == "MEAL_PLAN_DERIVED"
        )
        for row in after
    )
    manuals = [row for row in after if row["food_item_id"] == garlic_id]
    assert len(manuals) == 1
    assert qty(manuals[0]["required_quantity"]) == Decimal("4")
