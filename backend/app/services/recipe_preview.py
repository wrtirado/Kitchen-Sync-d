"""Read-only estimated cost / missing-ingredient preview for recipes."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import InventoryLot, Recipe
from app.models.meal_plan import MealPlanIngredient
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


def estimate_fifo_from_lots(
    lots: Iterable[InventoryLot],
    required_qty: Decimal,
) -> FifoEstimate:
    """Walk already-loaded lots oldest-first. Does not mutate lots."""
    if required_qty <= 0:
        return FifoEstimate(cost=None, priced_qty=ZERO)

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


def load_remaining_lots_by_food_item(
    db: Session,
    household_id: uuid.UUID,
) -> dict[uuid.UUID, list[InventoryLot]]:
    lots = list(
        db.scalars(
            select(InventoryLot)
            .where(
                InventoryLot.household_id == household_id,
                InventoryLot.remaining_quantity > 0,
            )
            .order_by(
                InventoryLot.food_item_id.asc(),
                InventoryLot.purchase_date.asc(),
                InventoryLot.created_at.asc(),
                InventoryLot.id.asc(),
            )
        ).all()
    )
    grouped: dict[uuid.UUID, list[InventoryLot]] = defaultdict(list)
    for lot in lots:
        grouped[lot.food_item_id].append(lot)
    return grouped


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
    return estimate_fifo_from_lots(lots, required_qty)


def covered_line_cost(estimate: FifoEstimate, required_qty: Decimal) -> Decimal | None:
    """Null unless priced lots cover the full required qty."""
    cost = estimate.cost
    if cost is not None and estimate.priced_qty < required_qty:
        return None
    return cost


def sum_priced_line_costs(costs: Iterable[Decimal | None]) -> Decimal | None:
    total = ZERO
    has_priced = False
    for cost in costs:
        if cost is None:
            continue
        has_priced = True
        total += cost
    return total if has_priced else None


def estimate_canonical_line_cost(
    lots_by_food: dict[uuid.UUID, list[InventoryLot]],
    food_item_id: uuid.UUID,
    required_qty: Decimal,
) -> Decimal | None:
    estimate = estimate_fifo_from_lots(
        lots_by_food.get(food_item_id, []),
        required_qty,
    )
    return covered_line_cost(estimate, required_qty)


def estimate_recipe_totals(
    db: Session,
    household_id: uuid.UUID,
    recipes: Iterable[Recipe],
    *,
    lots_by_food: dict[uuid.UUID, list[InventoryLot]] | None = None,
) -> dict[uuid.UUID, Decimal | None]:
    """FIFO totals per recipe using one household lot prefetch."""
    lots = lots_by_food if lots_by_food is not None else load_remaining_lots_by_food_item(
        db,
        household_id,
    )
    totals: dict[uuid.UUID, Decimal | None] = {}
    for recipe in recipes:
        line_costs: list[Decimal | None] = []
        for ingredient in recipe.ingredients:
            item = ingredient.food_item
            required = convert_units(
                _as_decimal(ingredient.quantity),
                ingredient.unit,
                item.canonical_unit,
            )
            line_costs.append(
                estimate_canonical_line_cost(lots, item.id, required)
            )
        totals[recipe.id] = sum_priced_line_costs(line_costs)
    return totals


def estimate_snapshot_cost(
    ingredients: Iterable[MealPlanIngredient],
    lots_by_food: dict[uuid.UUID, list[InventoryLot]],
) -> Decimal | None:
    line_costs = [
        estimate_canonical_line_cost(
            lots_by_food,
            ingredient.food_item_id,
            _as_decimal(ingredient.quantity_canonical),
        )
        for ingredient in ingredients
    ]
    return sum_priced_line_costs(line_costs)


def preview_recipe(
    db: Session,
    household_id: uuid.UUID,
    recipe_id: uuid.UUID,
) -> RecipePreviewRead:
    recipe = get_recipe_or_raise(db, household_id, recipe_id)
    rows: list[RecipePreviewIngredient] = []
    priced_count = 0
    missing_count = 0
    line_costs: list[Decimal | None] = []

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
        cost = covered_line_cost(estimate, required)
        if missing:
            missing_count += 1
        if cost is not None:
            priced_count += 1
        line_costs.append(cost)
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
        estimated_total_cost=sum_priced_line_costs(line_costs),
        priced_ingredient_count=priced_count,
        missing_ingredient_count=missing_count,
        ingredients=rows,
    )
