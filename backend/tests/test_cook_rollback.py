from decimal import Decimal

from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models import CookedMealCost, InventoryLot, InventoryTransaction
from tests.cook_helpers import client, isolated_headers, produce_item, recipe_with, plan_recipe, stock_lot


def test_cook_shortfall_does_not_mutate() -> None:
    headers = isolated_headers()
    onion = produce_item(headers, unit="lb")
    stock_lot(headers, onion, qty="1", cost="2")
    recipe_id = recipe_with(headers, onion, qty="4", unit="lb")
    instance_id = plan_recipe(headers, recipe_id)

    db = SessionLocal()
    try:
        before_tx = int(db.scalar(select(func.count()).select_from(InventoryTransaction)) or 0)
        before_cost = int(db.scalar(select(func.count()).select_from(CookedMealCost)) or 0)
    finally:
        db.close()

    response = client.post(
        f"/meal-plan/instances/{instance_id}/cook",
        headers=headers,
        json={"ingredients": [{"food_item_id": onion, "quantity": "4", "unit": "lb"}]},
    )
    assert response.status_code == 409
    detail = response.json()["detail"]
    assert detail["code"] == "insufficient_inventory"
    assert detail["deficiencies"]

    instance = client.get(f"/meal-plan/instances/{instance_id}", headers=headers)
    assert instance.json()["status"] == "PLANNED"

    db = SessionLocal()
    try:
        after_tx = int(db.scalar(select(func.count()).select_from(InventoryTransaction)) or 0)
        after_cost = int(db.scalar(select(func.count()).select_from(CookedMealCost)) or 0)
        lots = list(db.scalars(select(InventoryLot)).all())
        assert after_tx == before_tx
        assert after_cost == before_cost
    finally:
        db.close()

    history = client.get("/meal-plan/cooked", headers=headers)
    assert instance_id not in {row["id"] for row in history.json()["items"]}
