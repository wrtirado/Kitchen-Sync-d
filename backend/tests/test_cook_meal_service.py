from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.models import CookedMealCost, InventoryLot, InventoryTransaction
from app.models.meal_plan import MealPlanStatus
from app.services.cook_meal import AdjustedIngredient, cook_meal
from app.services.inventory_aggregates import get_allocated_quantity
from app.services.inventory_errors import InsufficientInventoryError
from app.services.meal_plan_errors import MealPlanValidationError
from tests.cook_helpers import make_cook_graph


def test_cook_meal_issues_fifo_and_releases_allocation() -> None:
    db, household, user, onion, instance = make_cook_graph(
        onion_qty="3",
        onion_stock="2",
        onion_cost="4",
        extra_lots=[("2", "6")],
    )
    try:
        result = cook_meal(db, household.id, instance.id, user.id)
        assert result.instance.status == MealPlanStatus.COOKED
        assert result.instance.cooked_at is not None
        assert result.total_actual_cost == Decimal("7")
        assert len(result.issues) == 1
        assert len(result.issues[0].lots) == 2
        assert result.issues[0].lots[0][1] == Decimal("2")
        assert result.issues[0].lots[1][1] == Decimal("1")
        remaining = list(
            db.scalars(
                select(InventoryLot)
                .where(InventoryLot.food_item_id == onion.id)
                .order_by(InventoryLot.purchase_date.asc())
            ).all()
        )
        assert remaining[0].remaining_quantity == Decimal("0")
        assert remaining[1].remaining_quantity == Decimal("1")
        tx_count = db.scalar(
            select(func.count()).select_from(InventoryTransaction).where(
                InventoryTransaction.source_id == instance.id
            )
        )
        assert tx_count == 2
        cost = db.scalar(
            select(CookedMealCost).where(
                CookedMealCost.meal_plan_instance_id == instance.id
            )
        )
        assert cost is not None
        assert cost.total_actual_cost == Decimal("7")
        assert get_allocated_quantity(db, household.id, onion.id) == Decimal("0")
    finally:
        db.close()


def test_cook_meal_rolls_back_on_shortage() -> None:
    db, household, user, onion, instance = make_cook_graph(
        onion_qty="5",
        onion_stock="1",
        onion_cost="2",
    )
    try:
        before = db.scalar(
            select(func.count()).select_from(InventoryTransaction)
        )
        with pytest.raises(InsufficientInventoryError) as exc:
            cook_meal(db, household.id, instance.id, user.id)
        assert exc.value.deficiencies
        db.refresh(instance)
        assert instance.status == MealPlanStatus.PLANNED
        lot = db.scalar(select(InventoryLot).where(InventoryLot.food_item_id == onion.id))
        assert lot.remaining_quantity == Decimal("1")
        after = db.scalar(select(func.count()).select_from(InventoryTransaction))
        assert after == before
        assert db.scalar(select(CookedMealCost).where(
            CookedMealCost.meal_plan_instance_id == instance.id
        )) is None
    finally:
        db.close()


def test_cook_meal_rejects_non_planned() -> None:
    db, household, user, _onion, instance = make_cook_graph()
    try:
        cook_meal(db, household.id, instance.id, user.id)
        with pytest.raises(MealPlanValidationError):
            cook_meal(db, household.id, instance.id, user.id)
    finally:
        db.close()


def test_cook_meal_uses_adjusted_quantities_not_snapshot() -> None:
    db, household, user, onion, instance = make_cook_graph(
        onion_qty="2",
        onion_stock="5",
        onion_cost="10",
    )
    try:
        result = cook_meal(
            db,
            household.id,
            instance.id,
            user.id,
            [AdjustedIngredient(food_item_id=onion.id, quantity=Decimal("1"), unit="lb")],
        )
        assert result.total_actual_cost == Decimal("2")
        lot = db.scalar(select(InventoryLot).where(InventoryLot.food_item_id == onion.id))
        assert lot.remaining_quantity == Decimal("4")
        snapshot_qty = instance.ingredients[0].quantity
        assert snapshot_qty == Decimal("2")
    finally:
        db.close()


def test_duplicate_cook_does_not_double_release() -> None:
    db, household, user, onion, instance = make_cook_graph()
    try:
        cook_meal(db, household.id, instance.id, user.id)
        allocated = get_allocated_quantity(db, household.id, onion.id)
        assert allocated == Decimal("0")
        with pytest.raises(MealPlanValidationError):
            cook_meal(db, household.id, instance.id, user.id)
        assert get_allocated_quantity(db, household.id, onion.id) == Decimal("0")
    finally:
        db.close()
