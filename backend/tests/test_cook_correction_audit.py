from decimal import Decimal

from sqlalchemy import select

from app.models import InventoryTransaction, MealCorrection
from app.models.meal_plan import MealPlanStatus
from app.services.cook_meal import AdjustedIngredient, cook_meal
from app.services.correct_meal import cook_related_transactions, correct_cooked_meal
from tests.cook_helpers import (
    client,
    isolated_headers,
    make_cook_graph,
    produce_item,
    recipe_with,
    plan_recipe,
    stock_lot,
)


def test_correction_creates_compensating_txs_and_keeps_history() -> None:
    db, household, user, onion, instance = make_cook_graph(
        onion_qty="2",
        onion_stock="5",
        onion_cost="10",
    )
    try:
        cook_meal(db, household.id, instance.id, user.id)
        original_txs = cook_related_transactions(db, instance.id)
        original_ids = {tx.id for tx in original_txs}
        assert original_txs

        result = correct_cooked_meal(
            db,
            household.id,
            instance.id,
            user.id,
            [AdjustedIngredient(food_item_id=onion.id, quantity=Decimal("1"), unit="lb")],
        )
        assert result.inventory_changed is True
        assert result.correction_id is not None
        assert result.total_actual_cost == Decimal("2")

        still = db.scalars(
            select(InventoryTransaction).where(InventoryTransaction.id.in_(original_ids))
        ).all()
        assert len(list(still)) == len(original_ids)

        correction = db.get(MealCorrection, result.correction_id)
        assert correction is not None
        assert correction.before_state
        assert correction.after_state
        assert correction.created_by == user.id

        db.refresh(instance)
        assert instance.status == MealPlanStatus.COOKED
        all_txs = cook_related_transactions(db, instance.id)
        assert len(all_txs) > len(original_txs)
    finally:
        db.close()


def test_correction_api_and_noop() -> None:
    headers = isolated_headers()
    onion = produce_item(headers, unit="lb")
    stock_lot(headers, onion, qty="4", cost="8")
    recipe_id = recipe_with(headers, onion, qty="2", unit="lb")
    instance_id = plan_recipe(headers, recipe_id)
    cooked = client.post(
        f"/meal-plan/instances/{instance_id}/cook",
        headers=headers,
        json={"ingredients": [{"food_item_id": onion, "quantity": "2", "unit": "lb"}]},
    )
    assert cooked.status_code == 200

    corrected = client.post(
        f"/meal-plan/instances/{instance_id}/correct",
        headers=headers,
        json={"ingredients": [{"food_item_id": onion, "quantity": "1", "unit": "lb"}]},
    )
    assert corrected.status_code == 200, corrected.text
    assert Decimal(corrected.json()["total_actual_cost"]) == Decimal("2")
    assert corrected.json()["inventory_changed"] is True

    history = client.get(f"/meal-plan/cooked/{instance_id}", headers=headers)
    assert history.status_code == 200
    types = {row["transaction_type"] for row in history.json()["lot_events"]}
    assert "cook_issue" in types
    assert "cook_correction" in types

    planned = client.post(
        f"/meal-plan/instances/{instance_id}/correct",
        headers=headers,
        json={"ingredients": [{"food_item_id": onion, "quantity": "1", "unit": "lb"}]},
    )
    assert planned.status_code == 200
    assert planned.json()["inventory_changed"] is False
