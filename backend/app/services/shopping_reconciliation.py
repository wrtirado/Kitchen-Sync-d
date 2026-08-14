"""Shopping list reconciliation hooks after domain mutations."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import uuid

from sqlalchemy.orm import Session


@dataclass(frozen=True, slots=True)
class AllocationSummaryItem:
    food_item_id: uuid.UUID
    actual: Decimal
    allocated: Decimal
    available: Decimal
    shortfall: Decimal


@dataclass(frozen=True, slots=True)
class AllocationSummary:
    household_id: uuid.UUID
    items: tuple[AllocationSummaryItem, ...]


@dataclass(frozen=True, slots=True)
class PlannedInstanceContext:
    instance_id: uuid.UUID
    recipe_id: uuid.UUID
    status: str
    operation: str


def after_successful_mutation(
    db: Session,
    household_id: uuid.UUID,
    *,
    commit: bool = True,
) -> None:
    """Shared post-mutation wrapper: rewrite meal-driven shopping lines."""
    from app.services.shopping_list import reconcile_from_shortfall

    reconcile_from_shortfall(db, household_id, commit=commit)


def on_allocation_changed(
    summary: AllocationSummary,
    planned_instance_context: PlannedInstanceContext,
    db: Session | None = None,
) -> None:
    """Phase 6 allocation hook; Phase 7 shopping list follows Shortfall."""
    _ = planned_instance_context
    if db is None:
        return None
    after_successful_mutation(db, summary.household_id)


@dataclass(frozen=True, slots=True)
class ShoppingRecalcResult:
    recalculated: bool
    item_count: int


def on_cooked_meal_changed(
    db: Session,
    household_id: uuid.UUID,
) -> None:
    """Phase 8 cook/correction hook point. Already routes through reconciliation."""
    after_successful_mutation(db, household_id)


def recompute(
    db: Session,
    instance_id: uuid.UUID,
    household_id: uuid.UUID,
) -> ShoppingRecalcResult:
    """Shared post-commit shopping trigger. Must not run inside a rolled-back tx."""
    _ = instance_id
    after_successful_mutation(db, household_id)
    from app.services.shopping_list import list_shopping_items

    items = list_shopping_items(db, household_id)
    return ShoppingRecalcResult(recalculated=True, item_count=len(items))


def recompute_after_cook(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
) -> ShoppingRecalcResult:
    return recompute(db, instance_id, household_id)


def recompute_after_correction(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
    *,
    inventory_changed: bool,
) -> ShoppingRecalcResult:
    if not inventory_changed:
        return ShoppingRecalcResult(recalculated=False, item_count=0)
    return recompute(db, instance_id, household_id)
