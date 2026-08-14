"""Read-only estimated cost / missing-ingredient preview for recipes."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import InventoryLot
from app.schemas.recipe import RecipePreviewIngredient, RecipePreviewRead
from app.services.inventory_aggregates import get_aggregate
from app.services.recipes import get_recipe_or_raise
from app.services.units import convert_units


ZERO = Decimal("0")


@dataclass(frozen=True, slots=True)
class FifoEstimate:
    cost: Decimal | None
    priced_qty: Decimal


def _as_decimal(value: object | None) -> Decimal:
    if value is None:
        return ZERO
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def estimate_fifo_cost(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
    required_qty: Decimal,
) -> FifoEstimate:
    """Plan FIFO cost from remaining lots. Does not lock or mutate lots."""
    if required_qty <= 0:
        return FifoEstimate(cost=None, priced_qty=ZERO)

    lots = list(
        db.scalars(
            select(InventoryLot)
            .where(
                InventoryLot.household_id == household_id,
                InventoryLot.food_item_id == food_item_id,
                InventoryLot.remaining_quantity > 0,
            )
            .order_by(
                InventoryLot.purchase_date.asc(),
                InventoryLot.created_at.asc(),
                InventoryLot.id.asc(),
            )
        ).all()
    )

    remaining = required_qty
    total_cost = ZERO
    priced_qty = ZERO
    for lot in lots:
        if remaining <= 0:
            break
        unit_cost = _as_decimal(lot.unit_cost)
        if unit_cost <= 0:
            continue
        available = _as_decimal(lot.remaining_quantity)
        taken = available if available <= remaining else remaining
        total_cost += taken * unit_cost
        priced_qty += taken
        remaining -= taken

    if priced_qty <= 0:
        return FifoEstimate(cost=None, priced_qty=ZERO)
    return FifoEstimate(cost=total_cost, priced_qty=priced_qty)


def preview_recipe(
    db: Session,
    household_id: uuid.UUID,
    recipe_id: uuid.UUID,
) -> RecipePreviewRead:
    recipe = get_recipe_or_raise(db, household_id, recipe_id)
    rows: list[RecipePreviewIngredient] = []
    priced_count = 0
    missing_count = 0
    total = ZERO
    has_priced = False

    ingredients = sorted(recipe.ingredients, key=lambda row: row.sort_order)
    for ingredient in ingredients:
        item = ingredient.food_item
        required = convert_units(
            _as_decimal(ingredient.quantity),
            ingredient.unit,
            item.canonical_unit,
        )
        aggregate = get_aggregate(db, household_id, item.id)
        actual = aggregate.actual
        missing = actual < required
        estimate = estimate_fifo_cost(db, household_id, item.id, required)
        cost = estimate.cost
        # Only treat cost as derivable when priced lots cover the required qty.
        if cost is not None and estimate.priced_qty < required:
            cost = None
        if missing:
            missing_count += 1
        if cost is not None:
            priced_count += 1
            total += cost
            has_priced = True
        rows.append(
            RecipePreviewIngredient(
                recipe_ingredient_id=ingredient.id,
                food_item_id=item.id,
                food_item_name=item.name,
                quantity=_as_decimal(ingredient.quantity),
                unit=ingredient.unit,
                required_canonical_qty=required,
                canonical_unit=item.canonical_unit,
                actual_qty=actual,
                missing=missing,
                estimated_cost=cost,
                estimated=True,
            )
        )

    return RecipePreviewRead(
        recipe_id=recipe.id,
        estimated=True,
        estimated_total_cost=total if has_priced else None,
        priced_ingredient_count=priced_count,
        missing_ingredient_count=missing_count,
        ingredients=rows,
    )
