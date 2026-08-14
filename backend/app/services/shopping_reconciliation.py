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


def on_cooked_meal_changed(
    db: Session,
    household_id: uuid.UUID,
) -> None:
    """Phase 8 cook/correction hook point. Already routes through reconciliation."""
    after_successful_mutation(db, household_id)
