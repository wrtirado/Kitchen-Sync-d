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


def test_checkoff_does_not_clear_requirement_and_manuals_stay() -> None:
    headers = seed_headers()
    onion_id = produce_item(headers)
    garlic_id = produce_item(headers, unit="oz")
    recipe_id = recipe_with(headers, onion_id, qty="2", unit="lb")
    plan_recipe(headers, recipe_id)
    derived = next(
        row
        for row in shopping_items(headers)
        if row["food_item_id"] == onion_id and row["source_type"] == "MEAL_PLAN_DERIVED"
    )
    manual = client.post(
        "/shopping-list/manual-items",
        headers=headers,
        json={
            "food_item_id": garlic_id,
            "required_quantity": "8",
            "unit": "oz",
            "notes": "keep me",
        },
    )
    assert manual.status_code == 201
    manual_id = manual.json()["id"]

    toggled = client.patch(
        f"/shopping-list/items/{derived['id']}",
        headers=headers,
        json={"checked": True},
    )
    assert toggled.status_code == 200
    inventory = client.get(f"/inventory/{onion_id}", headers=headers)
    assert qty(inventory.json()["shortfall"]) == Decimal("2.0000")
    still = next(
        row for row in shopping_items(headers) if row["id"] == derived["id"]
    )
    assert still["checked"] is True
    assert qty(still["required_quantity"]) == Decimal("2.0000")

    extra = recipe_with(headers, onion_id, qty="1", unit="lb")
    plan_recipe(headers, extra, meal_type="LUNCH")
    after = shopping_items(headers)
    manuals = [row for row in after if row["id"] == manual_id]
    assert len(manuals) == 1
    assert manuals[0]["notes"] == "keep me"
    assert qty(manuals[0]["required_quantity"]) == Decimal("8")
    derived_after = next(
        row
        for row in after
        if row["food_item_id"] == onion_id and row["source_type"] == "MEAL_PLAN_DERIVED"
    )
    assert qty(derived_after["required_quantity"]) == Decimal("3.0000")
