from decimal import Decimal
import uuid

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models import InventoryLot, InventoryTransaction
from app.schemas.recipe import (
    RecipeCreate,
    RecipeIngredientCreate,
    RecipeIngredientUpdate,
    RecipeUpdate,
)
from app.services.categories import list_categories
from app.services.food_items import create_food_item
from app.services.household_seed import create_household
from app.services.recipe_errors import RecipeNotFoundError, RecipeValidationError
from app.services.recipe_preview import estimate_recipe_totals, preview_recipe
from app.services.recipes import (
    create_recipe,
    deactivate_recipe,
    list_recipes,
    update_recipe,
)
from tests.inventory_helpers import add_lot


def _setup():
    db = SessionLocal()
    household = create_household(db, f"Recipe Home {uuid.uuid4()}")
    produce = next(c for c in list_categories(db, household.id) if c.name == "Produce")
    onion = create_food_item(
        db,
        household.id,
        name=f"Onion-{uuid.uuid4().hex[:8]}",
        category_id=produce.id,
        canonical_unit="lb",
    )
    garlic = create_food_item(
        db,
        household.id,
        name=f"Garlic-{uuid.uuid4().hex[:8]}",
        category_id=produce.id,
        canonical_unit="oz",
    )
    return db, household, onion, garlic


def test_schema_rejects_empty_name_and_nonpositive_qty() -> None:
    with pytest.raises(ValidationError):
        RecipeCreate(name="   ")
    with pytest.raises(ValidationError):
        RecipeIngredientCreate(
            food_item_id=uuid.uuid4(),
            quantity=Decimal("0"),
            unit="lb",
            sort_order=0,
        )


def test_create_recipe_with_canonical_ingredients() -> None:
    db, household, onion, garlic = _setup()
    try:
        recipe = create_recipe(
            db,
            household.id,
            RecipeCreate(
                name="  Soup  ",
                description="A template",
                instructions="Simmer",
                ingredients=[
                    RecipeIngredientCreate(
                        food_item_id=garlic.id,
                        quantity=Decimal("2"),
                        unit="oz",
                        sort_order=1,
                    ),
                    RecipeIngredientCreate(
                        food_item_id=onion.id,
                        quantity=Decimal("1"),
                        unit="lb",
                        notes="diced",
                        sort_order=0,
                    ),
                ],
            ),
        )
        assert recipe.name == "Soup"
        assert recipe.household_id == household.id
        assert recipe.active is True
        assert [row.sort_order for row in sorted(recipe.ingredients, key=lambda r: r.sort_order)] == [
            0,
            1,
        ]
        assert recipe.ingredients[0].food_item_id in {onion.id, garlic.id}
    finally:
        db.rollback()
        db.close()


def test_rejects_incompatible_unit_and_cross_household_food_item() -> None:
    db, household, onion, _garlic = _setup()
    other = create_household(db, f"Other {uuid.uuid4()}")
    other_cat = list_categories(db, other.id)[0]
    foreign = create_food_item(
        db,
        other.id,
        name="Foreign Flour",
        category_id=other_cat.id,
        canonical_unit="lb",
    )
    try:
        with pytest.raises(RecipeValidationError) as incompatible:
            create_recipe(
                db,
                household.id,
                RecipeCreate(
                    name="Bad unit",
                    ingredients=[
                        RecipeIngredientCreate(
                            food_item_id=onion.id,
                            quantity=Decimal("1"),
                            unit="cup",
                            sort_order=0,
                        )
                    ],
                ),
            )
        assert incompatible.value.code in {
            "incompatible_family",
            "incompatible_unit",
            "count_family_mismatch",
        }

        with pytest.raises(RecipeValidationError) as missing:
            create_recipe(
                db,
                household.id,
                RecipeCreate(
                    name="Foreign item",
                    ingredients=[
                        RecipeIngredientCreate(
                            food_item_id=foreign.id,
                            quantity=Decimal("1"),
                            unit="lb",
                            sort_order=0,
                        )
                    ],
                ),
            )
        assert missing.value.code == "not_found"
    finally:
        db.rollback()
        db.close()


def test_update_reconciles_ingredients_and_rolls_back() -> None:
    db, household, onion, garlic = _setup()
    try:
        recipe = create_recipe(
            db,
            household.id,
            RecipeCreate(
                name="Stew",
                ingredients=[
                    RecipeIngredientCreate(
                        food_item_id=onion.id,
                        quantity=Decimal("1"),
                        unit="lb",
                        sort_order=0,
                    )
                ],
            ),
        )
        onion_line = recipe.ingredients[0]
        updated = update_recipe(
            db,
            household.id,
            recipe.id,
            RecipeUpdate(
                ingredients=[
                    RecipeIngredientUpdate(
                        id=onion_line.id,
                        food_item_id=onion.id,
                        quantity=Decimal("2"),
                        unit="lb",
                        sort_order=0,
                    ),
                    RecipeIngredientUpdate(
                        food_item_id=garlic.id,
                        quantity=Decimal("4"),
                        unit="oz",
                        sort_order=1,
                    ),
                ]
            ),
        )
        assert len(updated.ingredients) == 2
        qty = next(i.quantity for i in updated.ingredients if i.food_item_id == onion.id)
        assert qty == Decimal("2")

        def fail_hook(index: int) -> None:
            raise RuntimeError("injected")

        monkey = pytest.MonkeyPatch()
        monkey.setattr(
            "app.services.recipes._after_ingredient_written",
            fail_hook,
        )
        with pytest.raises(RuntimeError):
            create_recipe(
                db,
                household.id,
                RecipeCreate(
                    name="Will rollback",
                    ingredients=[
                        RecipeIngredientCreate(
                            food_item_id=onion.id,
                            quantity=Decimal("1"),
                            unit="lb",
                            sort_order=0,
                        )
                    ],
                ),
            )
        monkey.undo()
        names = {r.name for r in list_recipes(db, household.id)}
        assert "Will rollback" not in names
    finally:
        db.rollback()
        db.close()


def test_deactivate_hides_from_list_without_inventory_writes() -> None:
    db, household, onion, _garlic = _setup()
    try:
        recipe = create_recipe(
            db,
            household.id,
            RecipeCreate(
                name="Hide me",
                ingredients=[
                    RecipeIngredientCreate(
                        food_item_id=onion.id,
                        quantity=Decimal("1"),
                        unit="lb",
                        sort_order=0,
                    )
                ],
            ),
        )
        txn_before = db.scalar(select(func.count()).select_from(InventoryTransaction))
        lot_before = db.scalar(select(func.count()).select_from(InventoryLot))
        deactivate_recipe(db, household.id, recipe.id)
        assert list_recipes(db, household.id) == []
        still = list_recipes(db, household.id, include_inactive=True)
        assert still[0].active is False
        txn_after = db.scalar(select(func.count()).select_from(InventoryTransaction))
        lot_after = db.scalar(select(func.count()).select_from(InventoryLot))
        assert txn_before == txn_after
        assert lot_before == lot_after
    finally:
        db.rollback()
        db.close()


def test_preview_fifo_cost_missing_and_unpriced() -> None:
    db, household, onion, garlic = _setup()
    try:
        add_lot(
            db,
            household.id,
            onion.id,
            qty="2",
            unit_cost="3",
            canonical_unit="lb",
        )
        recipe = create_recipe(
            db,
            household.id,
            RecipeCreate(
                name="Preview",
                ingredients=[
                    RecipeIngredientCreate(
                        food_item_id=onion.id,
                        quantity=Decimal("1"),
                        unit="lb",
                        sort_order=0,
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
        txn_before = db.scalar(select(func.count()).select_from(InventoryTransaction))
        preview = preview_recipe(db, household.id, recipe.id)
        assert preview.estimated is True
        onion_row = next(r for r in preview.ingredients if r.food_item_id == onion.id)
        garlic_row = next(r for r in preview.ingredients if r.food_item_id == garlic.id)
        assert onion_row.missing is False
        assert onion_row.estimated_cost == Decimal("3")
        assert garlic_row.missing is True
        assert garlic_row.estimated_cost is None
        assert preview.estimated_total_cost == Decimal("3")
        totals = estimate_recipe_totals(db, household.id, [recipe])
        assert totals[recipe.id] == Decimal("3")
        txn_after = db.scalar(select(func.count()).select_from(InventoryTransaction))
        assert txn_before == txn_after

        short = create_recipe(
            db,
            household.id,
            RecipeCreate(
                name="Short onion",
                ingredients=[
                    RecipeIngredientCreate(
                        food_item_id=onion.id,
                        quantity=Decimal("10"),
                        unit="lb",
                        sort_order=0,
                    )
                ],
            ),
        )
        short_preview = preview_recipe(db, household.id, short.id)
        assert short_preview.ingredients[0].missing is True
        assert short_preview.ingredients[0].estimated_cost is None
    finally:
        db.rollback()
        db.close()


def test_get_recipe_other_household_not_found() -> None:
    db, household, onion, _ = _setup()
    other = create_household(db, f"Other {uuid.uuid4()}")
    try:
        recipe = create_recipe(
            db,
            household.id,
            RecipeCreate(name="Private"),
        )
        with pytest.raises(RecipeNotFoundError):
            from app.services.recipes import get_recipe_or_raise

            get_recipe_or_raise(db, other.id, recipe.id)
        _ = onion
    finally:
        db.rollback()
        db.close()
