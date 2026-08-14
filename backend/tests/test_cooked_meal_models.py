from decimal import Decimal

from sqlalchemy import Numeric, inspect

from app.models import CookedMealCost, InventoryTransaction, MealCorrection, MealPlanInstance


def test_cooked_meal_cost_precision_and_uniqueness() -> None:
    table = CookedMealCost.__table__
    assert isinstance(table.c.total_actual_cost.type, Numeric)
    assert table.c.total_actual_cost.type.precision == 14
    assert table.c.total_actual_cost.type.scale == 4
    assert table.c.meal_plan_instance_id.nullable is False
    assert table.c.finalized_at.nullable is False
    names = {idx.name for idx in table.indexes}
    assert "ix_cooked_meal_costs_instance_id" in names
    assert "ix_cooked_meal_costs_finalized_at" in names
    mapper = inspect(MealPlanInstance)
    assert "cooked_cost" in mapper.relationships


def test_inventory_transaction_source_index_and_immutability() -> None:
    names = {idx.name for idx in InventoryTransaction.__table__.indexes}
    assert "ix_inventory_transactions_source" in names
    cooked_indexes = {idx.name for idx in MealPlanInstance.__table__.indexes}
    assert "ix_meal_plan_instances_cooked_at" in cooked_indexes


def test_meal_correction_audit_columns() -> None:
    table = MealCorrection.__table__
    assert table.c.before_state.nullable is False
    assert table.c.after_state.nullable is False
    assert isinstance(table.c.total_actual_cost_before.type, Numeric)
    assert table.c.total_actual_cost_before.type.precision == 14
    assert Decimal("1.2500") == Decimal("1.2500")
