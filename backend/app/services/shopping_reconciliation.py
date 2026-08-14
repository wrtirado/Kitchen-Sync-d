"""Phase 6 shopping reconciliation hooks. No-op until Phase 7."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import uuid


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


def on_allocation_changed(
    summary: AllocationSummary,
    planned_instance_context: PlannedInstanceContext,
) -> None:
    """Extension point for Phase 7 shopping list generation."""
    _ = (summary, planned_instance_context)
    return None
