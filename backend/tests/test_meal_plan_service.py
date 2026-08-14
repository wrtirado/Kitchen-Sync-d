from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch
import uuid

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import StatementError

from app.db.session import SessionLocal
from app.models import InventoryLot, InventoryTransaction, MealPlanInstance, MealPlanStatus
from app.schemas.meal_plan import MealPlanIngredientPatch, MealPlanInstanceCreate, MealPlanInstanceUpdate
from app.schemas.recipe import RecipeCreate, RecipeIngredientCreate, RecipeUpdate
from app.services.categories import list_categories
from app.services.food_items import create_food_item
from app.services.household_seed import create_household
from app.services.inventory_aggregates import get_allocated_quantity, get_inventory_summary
from app.services.meal_plan import (
    cancel_instance,
    create_instance_from_template,
    hard_delete_instance,
    list_instances_for_week,
    update_instance,
    update_meal_plan_ingredient,
)
from app.services.meal_plan_errors import MealPlanNotFoundError, MealPlanValidationError
from app.services.recipes import create_recipe, update_recipe
from app.services.shopping_reconciliation import (
    AllocationSummary,
    PlannedInstanceContext,
    on_allocation_changed,
)
from app.services.units import convert_units
from tests.inventory_helpers import add_lot, make_household_item


def _recipe(db, household, onion, garlic, *, qty="1", unit="lb"):
    return create_recipe(
        db,
        household.id,
        RecipeCreate(
            name="  Soup  ",
            ingredients=[
                RecipeIngredientCreate(
                    food_item_id=onion.id,
                    quantity=Decimal(qty),
                    unit=unit,
                    sort_order=0,
                    notes="diced",
                ),
                RecipeIngredientCreate(
                    food_item_id=garlic.id,
                    quantity=Decimal("2"),
                    unit="oz",
                    sort_order=1,
                ),
            ],
        ),
    )


def test_clone_is_independent_of_template_and_converts_canonical() -> None:
    db, household, onion, locations, user = make_household_item(unit="lb")
    produce = next(c for c in list_categories(db, household.id) if c.name == "Produce")
    garlic = create_food_item(
        db,
        household.id,
        name=f"Garlic-{uuid.uuid4().hex[:8]}",
        category_id=produce.id,
        canonical_unit="oz",
    )
    try:
        recipe = _recipe(db, household, onion, garlic, qty="8", unit="oz")
        instance = create_instance_from_template(
            db,
            household.id,
            user.id,
            MealPlanInstanceCreate(
                recipe_id=recipe.id,
                planned_date=date.today(),
                meal_type="DINNER",
            ),
        )
        assert instance.name_snapshot == "Soup"
        assert instance.status == MealPlanStatus.PLANNED
        assert instance.cooked_at is None
        onion_row = next(r for r in instance.ingredients if r.food_item_id == onion.id)
        assert onion_row.quantity == Decimal("8.0000")
        assert onion_row.unit == "oz"
        assert onion_row.quantity_canonical == convert_units(Decimal("8"), "oz", "lb")
        assert onion_row.notes == "diced"

        update_recipe(
            db,
            household.id,
            recipe.id,
            RecipeUpdate(
                name="Changed",
                ingredients=[],
            ),
        )
        db.refresh(instance)
        assert instance.name_snapshot == "Soup"
        assert len(instance.ingredients) == 2
        assert recipe.name == "Changed"
        assert recipe.ingredients == []
    finally:
        db.close()


def test_clone_rolls_back_on_partial_failure() -> None:
    db, household, onion, _locations, user = make_household_item()
    produce = next(c for c in list_categories(db, household.id) if c.name == "Produce")
    garlic = create_food_item(
        db,
        household.id,
        name=f"Garlic-{uuid.uuid4().hex[:8]}",
        category_id=produce.id,
        canonical_unit="oz",
    )
    try:
        recipe = _recipe(db, household, onion, garlic)
        before = db.scalar(select(func.count()).select_from(MealPlanInstance)) or 0
        with patch(
            "app.services.meal_plan._after_clone_ingredient",
            side_effect=RuntimeError("boom"),
        ):
            with pytest.raises(RuntimeError):
                create_instance_from_template(
                    db,
                    household.id,
                    user.id,
                    MealPlanInstanceCreate(
                        recipe_id=recipe.id,
                        planned_date=date.today(),
                        meal_type="LUNCH",
                    ),
                )
        after = db.scalar(select(func.count()).select_from(MealPlanInstance)) or 0
        assert after == before
    finally:
        db.close()


def test_allocation_math_clamp_shortfall_and_cancel() -> None:
    db, household, item, _locations, user = make_household_item()
    produce = next(c for c in list_categories(db, household.id) if c.name == "Produce")
    garlic = create_food_item(
        db,
        household.id,
        name=f"Garlic-{uuid.uuid4().hex[:8]}",
        category_id=produce.id,
        canonical_unit="oz",
    )
    try:
        add_lot(db, household.id, item.id, qty="1", unit_cost="2")
        recipe = _recipe(db, household, item, garlic, qty="1", unit="lb")
        first = create_instance_from_template(
            db,
            household.id,
            user.id,
            MealPlanInstanceCreate(
                recipe_id=recipe.id,
                planned_date=date.today(),
                meal_type="DINNER",
            ),
        )
        second = create_instance_from_template(
            db,
            household.id,
            user.id,
            MealPlanInstanceCreate(
                recipe_id=recipe.id,
                planned_date=date.today() + timedelta(days=1),
                meal_type="LUNCH",
            ),
        )
        summary = get_inventory_summary(db, household.id, item.id)
        assert summary.actual == Decimal("1.0000")
        assert summary.allocated == Decimal("2.0000")
        assert summary.available == Decimal("0")
        assert summary.shortfall == Decimal("1.0000")
        assert get_allocated_quantity(db, household.id, item.id) == Decimal("2.0000")

        remaining = db.scalar(
            select(InventoryLot.remaining_quantity).where(
                InventoryLot.food_item_id == item.id
            )
        )
        assert remaining == Decimal("1.0000")

        cancelled = cancel_instance(db, household.id, first.id)
        assert cancelled.status == MealPlanStatus.CANCELLED
        assert cancelled.cooked_at is None
        after = get_inventory_summary(db, household.id, item.id)
        assert after.allocated == Decimal("1.0000")
        assert after.available == Decimal("0")
        assert after.shortfall == Decimal("0")
        week = list_instances_for_week(db, household.id, date.today())
        ids = {row.id for row in week}
        assert first.id not in ids
        assert second.id in ids
    finally:
        db.close()


def test_edit_recomputes_canonical_and_rejects_non_planned() -> None:
    db, household, item, _locations, user = make_household_item()
    produce = next(c for c in list_categories(db, household.id) if c.name == "Produce")
    garlic = create_food_item(
        db,
        household.id,
        name=f"Garlic-{uuid.uuid4().hex[:8]}",
        category_id=produce.id,
        canonical_unit="oz",
    )
    try:
        recipe = _recipe(db, household, item, garlic)
        instance = create_instance_from_template(
            db,
            household.id,
            user.id,
            MealPlanInstanceCreate(
                recipe_id=recipe.id,
                planned_date=date.today(),
                meal_type="BREAKFAST",
            ),
        )
        onion_row = next(r for r in instance.ingredients if r.food_item_id == item.id)
        garlic_row = next(r for r in instance.ingredients if r.food_item_id == garlic.id)
        prior_garlic = garlic_row.quantity_canonical
        updated = update_meal_plan_ingredient(
            db,
            household.id,
            instance.id,
            MealPlanIngredientPatch(
                id=onion_row.id,
                food_item_id=item.id,
                quantity=Decimal("8"),
                unit="oz",
                sort_order=0,
            ),
        )
        onion_after = next(r for r in updated.ingredients if r.id == onion_row.id)
        garlic_after = next(r for r in updated.ingredients if r.id == garlic_row.id)
        assert onion_after.quantity_canonical == convert_units(Decimal("8"), "oz", "lb")
        assert garlic_after.quantity_canonical == prior_garlic

        instance.status = MealPlanStatus.COOKED
        db.commit()
        with pytest.raises(MealPlanValidationError):
            update_instance(
                db,
                household.id,
                instance.id,
                MealPlanInstanceUpdate(meal_type="SNACK"),
            )
    finally:
        db.close()


def test_hard_delete_only_for_planned() -> None:
    db, household, item, _locations, user = make_household_item()
    produce = next(c for c in list_categories(db, household.id) if c.name == "Produce")
    garlic = create_food_item(
        db,
        household.id,
        name=f"Garlic-{uuid.uuid4().hex[:8]}",
        category_id=produce.id,
        canonical_unit="oz",
    )
    try:
        recipe = _recipe(db, household, item, garlic)
        instance = create_instance_from_template(
            db,
            household.id,
            user.id,
            MealPlanInstanceCreate(
                recipe_id=recipe.id,
                planned_date=date.today(),
                meal_type="SNACK",
            ),
        )
        instance_id = instance.id
        hard_delete_instance(db, household.id, instance_id)
        with pytest.raises(MealPlanNotFoundError):
            hard_delete_instance(db, household.id, instance_id)

        other = create_instance_from_template(
            db,
            household.id,
            user.id,
            MealPlanInstanceCreate(
                recipe_id=recipe.id,
                planned_date=date.today(),
                meal_type="DINNER",
            ),
        )
        cancel_instance(db, household.id, other.id)
        with pytest.raises(MealPlanValidationError):
            hard_delete_instance(db, household.id, other.id)
    finally:
        db.close()


def test_schema_rejects_nonpositive_ingredient_qty() -> None:
    with pytest.raises(ValidationError):
        MealPlanIngredientPatch(
            food_item_id=uuid.uuid4(),
            quantity=Decimal("0"),
            unit="lb",
            sort_order=0,
        )


def test_invalid_status_assignment_rejected() -> None:
    db, household, item, _locations, user = make_household_item()
    produce = next(c for c in list_categories(db, household.id) if c.name == "Produce")
    garlic = create_food_item(
        db,
        household.id,
        name=f"Garlic-{uuid.uuid4().hex[:8]}",
        category_id=produce.id,
        canonical_unit="oz",
    )
    try:
        recipe = _recipe(db, household, item, garlic)
        instance = create_instance_from_template(
            db,
            household.id,
            user.id,
            MealPlanInstanceCreate(
                recipe_id=recipe.id,
                planned_date=date.today(),
                meal_type="DINNER",
            ),
        )
        instance.status = "NOPE"  # type: ignore[assignment]
        with pytest.raises((LookupError, StatementError, ValueError)):
            db.flush()
    finally:
        db.rollback()
        db.close()


def test_noop_reconciliation_hook_does_not_mutate() -> None:
    db, household, item, _locations, _user = make_household_item()
    try:
        txns = db.scalar(select(func.count()).select_from(InventoryTransaction)) or 0
        lots = db.scalar(select(func.count()).select_from(InventoryLot)) or 0
        on_allocation_changed(
            AllocationSummary(household_id=household.id, items=()),
            PlannedInstanceContext(
                instance_id=uuid.uuid4(),
                recipe_id=uuid.uuid4(),
                status="PLANNED",
                operation="create",
            ),
        )
        assert (db.scalar(select(func.count()).select_from(InventoryTransaction)) or 0) == txns
        assert (db.scalar(select(func.count()).select_from(InventoryLot)) or 0) == lots
    finally:
        db.close()
