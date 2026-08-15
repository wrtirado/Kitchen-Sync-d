"""Household weekly food-budget setting. Does not affect grocery purchases."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
import uuid

from sqlalchemy.orm import Session

from app.models import Household
from app.models.meal_plan import MealPlanInstance, MealPlanStatus, MealType
from app.schemas.household import HouseholdBudgetUpdate, HouseholdRead
from app.schemas.meal_plan import MealPlanWeekBudget
from app.services.recipe_preview import (
    estimate_snapshot_cost,
    load_remaining_lots_by_food_item,
)

ZERO = Decimal("0")
MONEY_QUANT = Decimal("0.0001")
WEEK_SLOT_COUNT = 7 * len(MealType)


def get_household_or_raise(db: Session, household_id: uuid.UUID) -> Household:
    household = db.get(Household, household_id)
    if household is None:
        raise LookupError("Household not found")
    return household


def get_budget(db: Session, household_id: uuid.UUID) -> HouseholdRead:
    household = get_household_or_raise(db, household_id)
    return HouseholdRead.model_validate(household)


def update_budget(
    db: Session,
    household_id: uuid.UUID,
    payload: HouseholdBudgetUpdate,
) -> HouseholdRead:
    household = get_household_or_raise(db, household_id)
    household.weekly_food_budget = payload.weekly_food_budget
    db.add(household)
    db.commit()
    db.refresh(household)
    return HouseholdRead.model_validate(household)


def instance_cost_map(
    db: Session,
    household_id: uuid.UUID,
    instances: list[MealPlanInstance],
) -> dict[uuid.UUID, tuple[Decimal | None, Decimal | None]]:
    lots = load_remaining_lots_by_food_item(db, household_id)
    costs: dict[uuid.UUID, tuple[Decimal | None, Decimal | None]] = {}
    for instance in instances:
        if instance.status == MealPlanStatus.COOKED:
            actual = (
                instance.cooked_cost.total_actual_cost
                if instance.cooked_cost is not None
                else None
            )
            costs[instance.id] = (None, actual)
        elif instance.status == MealPlanStatus.PLANNED:
            costs[instance.id] = (
                estimate_snapshot_cost(instance.ingredients, lots),
                None,
            )
        else:
            costs[instance.id] = (None, None)
    return costs


def week_budget_summary(
    db: Session,
    household_id: uuid.UUID,
    instances: list[MealPlanInstance],
    costs: dict[uuid.UUID, tuple[Decimal | None, Decimal | None]],
) -> MealPlanWeekBudget:
    household = db.get(Household, household_id)
    weekly = household.weekly_food_budget if household is not None else None
    spent = ZERO
    unpriced = 0
    occupied: set[tuple[object, object]] = set()
    for instance in instances:
        if instance.status == MealPlanStatus.CANCELLED:
            continue
        occupied.add((instance.planned_date, instance.meal_type))
        estimated, actual = costs.get(instance.id, (None, None))
        counted = actual if instance.status == MealPlanStatus.COOKED else estimated
        if counted is None:
            unpriced += 1
        else:
            spent += counted
    remaining_meals = WEEK_SLOT_COUNT - len(occupied)
    remaining = None
    target = None
    if weekly is not None:
        remaining = weekly - spent
        if remaining_meals > 0:
            target = (remaining / Decimal(remaining_meals)).quantize(
                MONEY_QUANT,
                rounding=ROUND_HALF_UP,
            )
    return MealPlanWeekBudget(
        weekly_budget=weekly,
        spent=spent,
        remaining=remaining,
        remaining_meals=remaining_meals,
        target_per_meal=target,
        unpriced_meal_count=unpriced,
    )
