"""Household-scoped recipe CRUD. Never writes inventory, lots, or transactions."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import uuid

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from app.models import Recipe, RecipeIngredient
from app.schemas.recipe import (
    RecipeCreate,
    RecipeIngredientCreate,
    RecipeIngredientUpdate,
    RecipeUpdate,
)
from app.services.food_items import get_food_item
from app.services.recipe_errors import (
    RecipeNotFoundError,
    RecipeValidationError,
)
from app.services.messages import QTY_POSITIVE
from app.services.units import (
    IncompatibleUnitError,
    UnknownUnitError,
    convert_units,
    validate_unit_compatibility,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _base_query(household_id: uuid.UUID) -> Select[tuple[Recipe]]:
    return (
        select(Recipe)
        .options(
            selectinload(Recipe.ingredients).selectinload(RecipeIngredient.food_item)
        )
        .where(Recipe.household_id == household_id)
    )


def list_recipes(
    db: Session,
    household_id: uuid.UUID,
    *,
    include_inactive: bool = False,
) -> list[Recipe]:
    statement = _base_query(household_id)
    if not include_inactive:
        statement = statement.where(Recipe.active.is_(True))
    statement = statement.order_by(Recipe.name.asc())
    return list(db.scalars(statement).all())


def get_recipe(
    db: Session,
    household_id: uuid.UUID,
    recipe_id: uuid.UUID,
) -> Recipe | None:
    return db.scalar(_base_query(household_id).where(Recipe.id == recipe_id))


def get_recipe_or_raise(
    db: Session,
    household_id: uuid.UUID,
    recipe_id: uuid.UUID,
) -> Recipe:
    recipe = get_recipe(db, household_id, recipe_id)
    if recipe is None:
        raise RecipeNotFoundError("Recipe not found")
    return recipe


def _assert_household(recipe: Recipe, household_id: uuid.UUID) -> None:
    if recipe.household_id != household_id:
        raise RecipeNotFoundError("Recipe not found")


def _validate_ingredient_against_food_item(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
    quantity: Decimal,
    unit: str,
    *,
    field_prefix: str = "ingredients",
) -> None:
    item = get_food_item(db, household_id, food_item_id)
    if item is None:
        raise RecipeValidationError(
            "Food item not found",
            field=f"{field_prefix}.food_item_id",
            code="not_found",
        )
    if quantity <= 0:
        raise RecipeValidationError(
            QTY_POSITIVE,
            field=f"{field_prefix}.quantity",
            code="invalid_quantity",
        )
    compatibility = validate_unit_compatibility(unit, item.canonical_unit)
    if not compatibility.ok:
        raise RecipeValidationError(
            compatibility.reason or "Incompatible unit",
            field=f"{field_prefix}.unit",
            code=compatibility.code or "incompatible_unit",
            validation=compatibility,
        )
    try:
        converted = convert_units(quantity, unit, item.canonical_unit)
    except UnknownUnitError as exc:
        raise RecipeValidationError(
            str(exc),
            field=f"{field_prefix}.unit",
            code="unknown_unit",
        ) from exc
    except IncompatibleUnitError as exc:
        raise RecipeValidationError(
            "Incompatible unit",
            field=f"{field_prefix}.unit",
            code="incompatible_unit",
        ) from exc
    if converted <= 0:
        raise RecipeValidationError(
            "quantity must convert to a positive canonical quantity",
            field=f"{field_prefix}.quantity",
            code="invalid_quantity",
        )


def _after_ingredient_written(index: int) -> None:
    """Test hook: integration tests may monkeypatch this to inject failures."""
    return None


def _sorted_ingredients(
    rows: list[RecipeIngredientCreate] | list[RecipeIngredientUpdate],
) -> list[RecipeIngredientCreate] | list[RecipeIngredientUpdate]:
    return sorted(rows, key=lambda row: row.sort_order)


def _replace_ingredients(
    db: Session,
    household_id: uuid.UUID,
    recipe: Recipe,
    incoming: list[RecipeIngredientCreate] | list[RecipeIngredientUpdate],
) -> None:
    ordered = _sorted_ingredients(incoming)
    for index, row in enumerate(ordered):
        _validate_ingredient_against_food_item(
            db,
            household_id,
            row.food_item_id,
            row.quantity,
            row.unit,
            field_prefix=f"ingredients[{index}]",
        )

    existing_by_id = {
        ingredient.id: ingredient for ingredient in list(recipe.ingredients)
    }
    keep_ids: set[uuid.UUID] = set()
    for row in ordered:
        incoming_id = getattr(row, "id", None)
        notes = row.notes.strip() if row.notes else None
        if notes == "":
            notes = None
        if incoming_id is not None and incoming_id in existing_by_id:
            ingredient = existing_by_id[incoming_id]
            ingredient.food_item_id = row.food_item_id
            ingredient.quantity = row.quantity
            ingredient.unit = row.unit
            ingredient.notes = notes
            ingredient.sort_order = row.sort_order
            keep_ids.add(incoming_id)
        else:
            ingredient = RecipeIngredient(
                recipe_id=recipe.id,
                food_item_id=row.food_item_id,
                quantity=row.quantity,
                unit=row.unit,
                notes=notes,
                sort_order=row.sort_order,
            )
            db.add(ingredient)
            recipe.ingredients.append(ingredient)

    for ingredient in list(recipe.ingredients):
        if ingredient.id in existing_by_id and ingredient.id not in keep_ids:
            recipe.ingredients.remove(ingredient)
            db.delete(ingredient)


def create_recipe(
    db: Session,
    household_id: uuid.UUID,
    payload: RecipeCreate,
    *,
    commit: bool = True,
) -> Recipe:
    name = payload.name.strip()
    if not name:
        raise RecipeValidationError(
            "name is required",
            field="name",
            code="required",
        )

    try:
        recipe = Recipe(
            household_id=household_id,
            name=name,
            description=_blank_to_none(payload.description),
            instructions=_blank_to_none(payload.instructions),
            active=payload.active,
        )
        db.add(recipe)
        db.flush()
        _replace_ingredients(db, household_id, recipe, payload.ingredients)
        _after_ingredient_written(len(payload.ingredients))
        if commit:
            db.commit()
        else:
            db.flush()
    except Exception:
        if commit:
            db.rollback()
        raise

    return get_recipe_or_raise(db, household_id, recipe.id)


def update_recipe(
    db: Session,
    household_id: uuid.UUID,
    recipe_id: uuid.UUID,
    payload: RecipeUpdate,
    *,
    commit: bool = True,
) -> Recipe:
    recipe = get_recipe_or_raise(db, household_id, recipe_id)
    _assert_household(recipe, household_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise RecipeValidationError(
            "No fields provided to update",
            field=None,
            code="empty",
        )

    try:
        if "name" in updates and payload.name is not None:
            recipe.name = payload.name.strip()
        if "description" in updates:
            recipe.description = _blank_to_none(payload.description)
        if "instructions" in updates:
            recipe.instructions = _blank_to_none(payload.instructions)
        if "active" in updates and payload.active is not None:
            recipe.active = payload.active
        recipe.updated_at = _utcnow()
        if "ingredients" in updates and payload.ingredients is not None:
            _replace_ingredients(db, household_id, recipe, payload.ingredients)
        if commit:
            db.commit()
        else:
            db.flush()
    except Exception:
        if commit:
            db.rollback()
        raise

    return get_recipe_or_raise(db, household_id, recipe.id)


def deactivate_recipe(
    db: Session,
    household_id: uuid.UUID,
    recipe_id: uuid.UUID,
    *,
    commit: bool = True,
) -> Recipe:
    recipe = get_recipe_or_raise(db, household_id, recipe_id)
    recipe.active = False
    recipe.updated_at = _utcnow()
    if commit:
        db.commit()
    else:
        db.flush()
    return get_recipe_or_raise(db, household_id, recipe.id)


def _blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
