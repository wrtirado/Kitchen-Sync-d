from datetime import date
from decimal import Decimal

from tests.cook_helpers import client, headers_for, isolated_headers, produce_item, recipe_with, plan_recipe, stock_lot


def test_cook_endpoint_happy_path_history_and_allocation() -> None:
    headers = isolated_headers()
    onion = produce_item(headers, unit="lb")
    stock_lot(headers, onion, qty="4", cost="8", unit="lb", purchase_date="2026-08-01")
    stock_lot(headers, onion, qty="2", cost="6", unit="lb", purchase_date="2026-08-02")
    recipe_id = recipe_with(headers, onion, qty="5", unit="lb")
    instance_id = plan_recipe(headers, recipe_id)

    cooked = client.post(
        f"/meal-plan/instances/{instance_id}/cook",
        headers=headers,
        json={
            "ingredients": [
                {"food_item_id": onion, "quantity": "5", "unit": "lb"},
            ]
        },
    )
    assert cooked.status_code == 200, cooked.text
    body = cooked.json()
    assert body["instance"]["status"] == "COOKED"
    assert body["cooked_at"]
    assert Decimal(body["total_actual_cost"]) == Decimal("11")
    assert len(body["issues"][0]["lots"]) == 2
    assert body["shopping"]["recalculated"] is True

    detail = client.get(f"/meal-plan/instances/{instance_id}", headers=headers)
    assert detail.json()["status"] == "COOKED"
    assert Decimal(detail.json()["impact"][0]["allocated"]) == Decimal("0")

    history = client.get("/meal-plan/cooked", headers=headers)
    assert history.status_code == 200
    ids = {row["id"] for row in history.json()["items"]}
    assert instance_id in ids

    cooked_detail = client.get(f"/meal-plan/cooked/{instance_id}", headers=headers)
    assert cooked_detail.status_code == 200
    assert Decimal(cooked_detail.json()["total_actual_cost"]) == Decimal("11")
    assert cooked_detail.json()["lot_events"]

    repeat = client.post(
        f"/meal-plan/instances/{instance_id}/cook",
        headers=headers,
        json={"ingredients": None},
    )
    assert repeat.status_code == 409


def test_cook_endpoint_auth_and_payload_shape() -> None:
    assert client.post("/meal-plan/instances/00000000-0000-0000-0000-000000000001/cook").status_code == 401
    headers = isolated_headers()
    onion = produce_item(headers)
    stock_lot(headers, onion, qty="2", cost="2")
    recipe_id = recipe_with(headers, onion, qty="1", unit="lb")
    instance_id = plan_recipe(headers, recipe_id)
    cooked = client.post(
        f"/meal-plan/instances/{instance_id}/cook",
        headers=headers,
        json={},
    )
    assert cooked.status_code == 200
    assert "total_actual_cost" in cooked.json()
    assert "issues" in cooked.json()
