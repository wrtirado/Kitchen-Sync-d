from decimal import Decimal

from tests.shopping_helpers import (
    client,
    isolated_headers,
    plan_recipe,
    produce_item,
    qty,
    recipe_with,
    seed_headers,
    shopping_items,
)


def test_shopping_list_requires_auth() -> None:
    assert client.get("/shopping-list").status_code == 401
    assert client.post("/shopping-list/manual-items", json={}).status_code == 401


def test_get_shopping_list_is_read_only_and_household_scoped() -> None:
    headers = seed_headers()
    other = isolated_headers()
    item_id = produce_item(headers)
    recipe_id = recipe_with(headers, item_id, qty="1", unit="lb")
    plan_recipe(headers, recipe_id)
    listed = shopping_items(headers)
    assert any(row["food_item_id"] == item_id for row in listed)
    before = client.get("/shopping-list", headers=headers).json()
    after = client.get("/shopping-list", headers=headers).json()
    assert before == after
    assert shopping_items(other) == []
    assert "actual" not in listed[0]
    assert "allocated" not in listed[0]


def test_manual_crud_checked_and_derived_guards() -> None:
    headers = seed_headers()
    other = isolated_headers()
    onion_id = produce_item(headers)
    garlic_id = produce_item(headers, unit="oz")
    recipe_id = recipe_with(headers, onion_id, qty="2", unit="lb")
    plan_recipe(headers, recipe_id)

    created = client.post(
        "/shopping-list/manual-items",
        headers=headers,
        json={
            "food_item_id": garlic_id,
            "required_quantity": "4",
            "unit": "oz",
            "notes": "from pantry list",
        },
    )
    assert created.status_code == 201
    manual_id = created.json()["id"]
    assert created.json()["source_type"] == "MANUAL"
    duplicate = client.post(
        "/shopping-list/manual-items",
        headers=headers,
        json={
            "food_item_id": garlic_id,
            "required_quantity": "1",
            "unit": "oz",
        },
    )
    assert duplicate.status_code == 409

    patched = client.patch(
        f"/shopping-list/items/{manual_id}",
        headers=headers,
        json={"required_quantity": "5", "checked": True, "notes": "updated"},
    )
    assert patched.status_code == 200
    assert qty(patched.json()["required_quantity"]) == Decimal("5")
    assert patched.json()["checked"] is True

    derived = next(
        row
        for row in shopping_items(headers)
        if row["food_item_id"] == onion_id and row["source_type"] == "MEAL_PLAN_DERIVED"
    )
    blocked = client.patch(
        f"/shopping-list/items/{derived['id']}",
        headers=headers,
        json={"required_quantity": "99"},
    )
    assert blocked.status_code == 400
    assert blocked.json()["detail"]["code"] == "derived_immutable"

    checked = client.patch(
        f"/shopping-list/items/{derived['id']}",
        headers=headers,
        json={"checked": True},
    )
    assert checked.status_code == 200
    assert checked.json()["checked"] is True
    assert qty(checked.json()["required_quantity"]) == qty(derived["required_quantity"])

    assert (
        client.patch(
            f"/shopping-list/items/{manual_id}",
            headers=other,
            json={"checked": False},
        ).status_code
        == 404
    )
    assert client.delete(f"/shopping-list/items/{derived['id']}", headers=headers).status_code == 400
    assert client.delete(f"/shopping-list/items/{manual_id}", headers=headers).status_code == 204
    remaining = shopping_items(headers)
    assert all(row["id"] != manual_id for row in remaining)


def test_prefill_trip_maps_active_lines() -> None:
    headers = seed_headers()
    item_id = produce_item(headers)
    recipe_id = recipe_with(headers, item_id, qty="2", unit="lb")
    plan_recipe(headers, recipe_id)
    listed = shopping_items(headers)
    prefill = client.get("/shopping-list/prefill-trip", headers=headers)
    assert prefill.status_code == 200
    assert len(prefill.json()["items"]) == len(listed)
    assert prefill.json()["items"][0]["food_item_id"] == listed[0]["food_item_id"]
    assert prefill.json()["items"][0]["planned_qty"] == listed[0]["required_quantity"]


def test_rejected_trip_does_not_change_list() -> None:
    headers = seed_headers()
    before = shopping_items(headers)
    failed = client.post(
        "/grocery-trips",
        headers=headers,
        json={
            "store": "Nope",
            "purchase_date": "2026-08-14",
            "purchase_lines": [],
        },
    )
    assert failed.status_code in {400, 422}
    assert shopping_items(headers) == before
