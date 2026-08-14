from decimal import Decimal

from app.models.shopping_list import ShoppingListSourceType
from app.schemas.shopping_list import ShoppingListManualCreate
from app.services.shopping_list import (
    create_manual_item,
    derived_lines_from_shortfall,
    list_shopping_items,
    reconcile_from_shortfall,
)
from app.services.recipes import create_recipe
from app.schemas.recipe import RecipeCreate, RecipeIngredientCreate
from app.services.meal_plan import create_instance_from_template
from app.schemas.meal_plan import MealPlanInstanceCreate
from datetime import date
from tests.inventory_helpers import make_household_item


def test_reconcile_is_idempotent_and_preserves_manual() -> None:
    db, household, item, _locations, user = make_household_item(unit="lb")
    garlic = None
    try:
        from app.services.categories import list_categories
        from app.services.food_items import create_food_item

        produce = next(c for c in list_categories(db, household.id) if c.name == "Produce")
        garlic = create_food_item(
            db,
            household.id,
            name="Garlic-shop",
            category_id=produce.id,
            canonical_unit="oz",
        )
        recipe = create_recipe(
            db,
            household.id,
            RecipeCreate(
                name="Soup",
                ingredients=[
                    RecipeIngredientCreate(
                        food_item_id=item.id,
                        quantity=Decimal("2"),
                        unit="lb",
                        sort_order=0,
                    )
                ],
            ),
        )
        create_instance_from_template(
            db,
            household.id,
            user.id,
            MealPlanInstanceCreate(
                recipe_id=recipe.id,
                planned_date=date.today(),
                meal_type="DINNER",
            ),
        )
        first = reconcile_from_shortfall(db, household.id)
        derived = [
            row
            for row in first
            if row.source_type == ShoppingListSourceType.MEAL_PLAN_DERIVED
        ]
        assert len(derived) == 1
        assert derived[0].food_item_id == item.id
        assert derived[0].required_quantity == Decimal("2.0000")

        create_manual_item(
            db,
            household.id,
            ShoppingListManualCreate(
                food_item_id=garlic.id,
                required_quantity=Decimal("3"),
                unit="oz",
            ),
        )
        second = reconcile_from_shortfall(db, household.id)
        third = reconcile_from_shortfall(db, household.id)
        assert len(second) == len(third) == 2
        manuals = [
            row for row in third if row.source_type == ShoppingListSourceType.MANUAL
        ]
        assert len(manuals) == 1
        assert manuals[0].required_quantity == Decimal("3.0000")

        snapshot = derived_lines_from_shortfall(db, household.id)
        assert item.id in snapshot
        listed = list_shopping_items(db, household.id)
        assert listed[0].source_type == ShoppingListSourceType.MEAL_PLAN_DERIVED
    finally:
        db.close()
