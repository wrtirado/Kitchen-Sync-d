"""Atomic Mark Cooked: FIFO issuance, cost summary, and allocation release."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import CookedMealCost, InventoryLot, InventoryTransaction
from app.models.meal_plan import (
    MealPlanIngredient,
    MealPlanInstance,
    MealPlanStatus,
)
from app.services.fifo import FifoResult, consume_inventory
from app.services.food_items import get_food_item
from app.services.inventory_aggregates import get_inventory_summary
from app.services.inventory_errors import (
    InsufficientActual,
    InsufficientInventoryError,
)
from app.services.meal_plan_errors import (
    MealPlanNotFoundError,
    MealPlanValidationError,
)
from app.services.messages import QTY_POSITIVE
from app.services.units import (
    IncompatibleUnitError,
    UnknownUnitError,
    convert_units,
    validate_unit_compatibility,
)


TXN_COOK_ISSUE = "cook_issue"
SOURCE_COOK_ISSUE = "cook_issue"
ZERO = Decimal("0")


@dataclass(frozen=True, slots=True)
class AdjustedIngredient:
    food_item_id: uuid.UUID
    quantity: Decimal
    unit: str


@dataclass(frozen=True, slots=True)
class IngredientIssueDetail:
    food_item_id: uuid.UUID
    food_item_name: str
    quantity: Decimal
    unit: str
    quantity_canonical: Decimal
    canonical_unit: str
    cost: Decimal
    lots: tuple[tuple[uuid.UUID, Decimal, Decimal], ...]


@dataclass(frozen=True, slots=True)
class CookMealResult:
    instance: MealPlanInstance
    total_actual_cost: Decimal
    cooked_at: datetime
    issues: tuple[IngredientIssueDetail, ...]
    shopping_recalculated: bool
    shopping_item_count: int


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_decimal(value: Decimal | int | str) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _canonical_quantity(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
    quantity: Decimal,
    unit: str,
    *,
    field_prefix: str,
) -> tuple[Decimal, str, str]:
    item = get_food_item(db, household_id, food_item_id)
    if item is None:
        raise MealPlanValidationError(
            "Food item not found",
            field=f"{field_prefix}.food_item_id",
            code="not_found",
        )
    qty = _as_decimal(quantity)
    if qty <= 0:
        raise MealPlanValidationError(
            QTY_POSITIVE,
            field=f"{field_prefix}.quantity",
            code="invalid_quantity",
        )
    compatibility = validate_unit_compatibility(unit, item.canonical_unit)
    if not compatibility.ok:
        raise MealPlanValidationError(
            compatibility.reason or "Incompatible unit",
            field=f"{field_prefix}.unit",
            code=compatibility.code or "incompatible_unit",
            validation=compatibility,
        )
    try:
        converted = convert_units(qty, unit, item.canonical_unit)
    except UnknownUnitError as exc:
        raise MealPlanValidationError(
            str(exc),
            field=f"{field_prefix}.unit",
            code="unknown_unit",
        ) from exc
    except IncompatibleUnitError as exc:
        raise MealPlanValidationError(
            "Incompatible unit",
            field=f"{field_prefix}.unit",
            code="incompatible_unit",
        ) from exc
    if converted <= 0:
        raise MealPlanValidationError(
            "quantity must convert to a positive canonical quantity",
            field=f"{field_prefix}.quantity",
            code="invalid_quantity",
        )
    return converted, item.canonical_unit, item.name


def lock_instance(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
) -> MealPlanInstance:
    instance = db.scalar(
        select(MealPlanInstance)
        .options(
            selectinload(MealPlanInstance.ingredients).selectinload(
                MealPlanIngredient.food_item
            ),
            selectinload(MealPlanInstance.cooked_cost),
        )
        .where(
            MealPlanInstance.household_id == household_id,
            MealPlanInstance.id == instance_id,
        )
        .with_for_update()
    )
    if instance is None:
        raise MealPlanNotFoundError("Meal plan instance not found")
    return instance


def _ingredients_from_snapshot(
    instance: MealPlanInstance,
) -> list[AdjustedIngredient]:
    return [
        AdjustedIngredient(
            food_item_id=row.food_item_id,
            quantity=_as_decimal(row.quantity),
            unit=row.unit,
        )
        for row in sorted(instance.ingredients, key=lambda item: item.sort_order)
    ]


def apply_fifo_issue(
    db: Session,
    household_id: uuid.UUID,
    user_id: uuid.UUID,
    food_item_id: uuid.UUID,
    result: FifoResult,
    *,
    transaction_type: str,
    source_type: str,
    source_id: uuid.UUID,
    reason: str | None = None,
) -> None:
    lot_ids = [row.lot_id for row in result.lot_breakdown]
    lots_by_id = {
        lot.id: lot
        for lot in db.scalars(
            select(InventoryLot)
            .where(InventoryLot.id.in_(lot_ids))
            .with_for_update()
        ).all()
    }
    now = _utcnow()
    for row in result.lot_breakdown:
        lot = lots_by_id[row.lot_id]
        remaining = _as_decimal(lot.remaining_quantity) - row.quantity_consumed
        if remaining < 0:
            raise InsufficientActual(shortfall=-remaining)
        lot.remaining_quantity = remaining
        lot.updated_at = now
        db.add(
            InventoryTransaction(
                household_id=household_id,
                food_item_id=food_item_id,
                inventory_lot_id=lot.id,
                transaction_type=transaction_type,
                quantity_delta=-row.quantity_consumed,
                cost_delta=-row.cost_consumed,
                source_type=source_type,
                source_id=source_id,
                reason=reason,
                created_by=user_id,
            )
        )


def restore_lot_quantity(
    db: Session,
    household_id: uuid.UUID,
    user_id: uuid.UUID,
    food_item_id: uuid.UUID,
    lot: InventoryLot,
    quantity: Decimal,
    cost: Decimal,
    *,
    transaction_type: str,
    source_type: str,
    source_id: uuid.UUID,
    reason: str | None = None,
) -> None:
    qty = _as_decimal(quantity)
    if qty <= 0:
        return
    remaining = _as_decimal(lot.remaining_quantity) + qty
    original = _as_decimal(lot.original_quantity)
    if remaining > original:
        remaining = original
    lot.remaining_quantity = remaining
    lot.updated_at = _utcnow()
    db.add(
        InventoryTransaction(
            household_id=household_id,
            food_item_id=food_item_id,
            inventory_lot_id=lot.id,
            transaction_type=transaction_type,
            quantity_delta=qty,
            cost_delta=cost,
            source_type=source_type,
            source_id=source_id,
            reason=reason,
            created_by=user_id,
        )
    )


def upsert_cooked_cost(
    db: Session,
    household_id: uuid.UUID,
    instance: MealPlanInstance,
    total_actual_cost: Decimal,
    *,
    finalized_at: datetime,
) -> CookedMealCost:
    existing = instance.cooked_cost
    if existing is None:
        existing = db.scalar(
            select(CookedMealCost).where(
                CookedMealCost.meal_plan_instance_id == instance.id
            )
        )
    if existing is None:
        existing = CookedMealCost(
            household_id=household_id,
            meal_plan_instance_id=instance.id,
            total_actual_cost=total_actual_cost,
            finalized_at=finalized_at,
        )
        db.add(existing)
        instance.cooked_cost = existing
    else:
        existing.total_actual_cost = total_actual_cost
        existing.finalized_at = finalized_at
    return existing


def mark_instance_cooked(
    instance: MealPlanInstance,
    *,
    cooked_at: datetime,
) -> None:
    """Idempotent status transition: PLANNED -> COOKED. COOKED is a no-op."""
    if instance.status == MealPlanStatus.COOKED:
        return
    if instance.status != MealPlanStatus.PLANNED:
        raise MealPlanValidationError(
            "Only planned instances can be cooked",
            field="status",
            code="not_cookable",
        )
    instance.status = MealPlanStatus.COOKED
    instance.cooked_at = cooked_at
    instance.updated_at = cooked_at


def _plan_issues(
    db: Session,
    household_id: uuid.UUID,
    adjusted: list[AdjustedIngredient],
) -> tuple[
    list[tuple[AdjustedIngredient, Decimal, str, str, FifoResult]],
    list[dict],
    Decimal,
]:
    planned: list[tuple[AdjustedIngredient, Decimal, str, str, FifoResult]] = []
    deficiencies: list[dict] = []
    total_short = ZERO
    for index, row in enumerate(adjusted):
        canonical, canonical_unit, name = _canonical_quantity(
            db,
            household_id,
            row.food_item_id,
            row.quantity,
            row.unit,
            field_prefix=f"ingredients[{index}]",
        )
        summary = get_inventory_summary(db, household_id, row.food_item_id)
        available = summary.actual
        try:
            result = consume_inventory(
                db,
                household_id,
                row.food_item_id,
                canonical,
                canonical_unit=canonical_unit,
            )
        except InsufficientInventoryError as exc:
            shortfall = exc.shortfall
            total_short += shortfall
            deficiencies.append(
                {
                    "food_item_id": str(row.food_item_id),
                    "food_item_name": name,
                    "requested": format(canonical, "f"),
                    "available": format(available, "f"),
                    "shortfall": format(shortfall, "f"),
                    "unit": canonical_unit,
                }
            )
            continue
        planned.append((row, canonical, canonical_unit, name, result))
    return planned, deficiencies, total_short


def cook_meal(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
    actor_id: uuid.UUID,
    adjusted_ingredients: list[AdjustedIngredient] | None = None,
    *,
    commit: bool = True,
) -> CookMealResult:
    """Issue FIFO inventory and finalize a planned instance in one transaction."""
    try:
        instance = lock_instance(db, household_id, instance_id)
        if instance.status != MealPlanStatus.PLANNED:
            raise MealPlanValidationError(
                "Only planned instances can be cooked",
                field="status",
                code="not_cookable",
            )

        incoming = adjusted_ingredients
        if incoming is None:
            incoming = _ingredients_from_snapshot(instance)
        if not incoming:
            raise MealPlanValidationError(
                "At least one ingredient is required to cook",
                field="ingredients",
                code="empty",
            )

        planned, deficiencies, total_short = _plan_issues(
            db, household_id, incoming
        )
        if deficiencies:
            raise InsufficientInventoryError(
                total_short,
                deficiencies=deficiencies,
            )

        cooked_at = _utcnow()
        issues: list[IngredientIssueDetail] = []
        total_cost = ZERO
        for row, canonical, canonical_unit, name, fifo in planned:
            apply_fifo_issue(
                db,
                household_id,
                actor_id,
                row.food_item_id,
                fifo,
                transaction_type=TXN_COOK_ISSUE,
                source_type=SOURCE_COOK_ISSUE,
                source_id=instance.id,
            )
            total_cost += fifo.total_cost
            issues.append(
                IngredientIssueDetail(
                    food_item_id=row.food_item_id,
                    food_item_name=name,
                    quantity=row.quantity,
                    unit=row.unit,
                    quantity_canonical=canonical,
                    canonical_unit=canonical_unit,
                    cost=fifo.total_cost,
                    lots=tuple(
                        (
                            breakdown.lot_id,
                            breakdown.quantity_consumed,
                            breakdown.cost_consumed,
                        )
                        for breakdown in fifo.lot_breakdown
                    ),
                )
            )

        mark_instance_cooked(instance, cooked_at=cooked_at)
        upsert_cooked_cost(
            db,
            household_id,
            instance,
            total_cost,
            finalized_at=cooked_at,
        )

        if commit:
            db.commit()
        else:
            db.flush()
    except Exception:
        if commit:
            db.rollback()
        raise

    shopping_recalculated = False
    shopping_item_count = 0
    if commit:
        from app.services.shopping_reconciliation import recompute_after_cook

        shopping = recompute_after_cook(db, household_id, instance_id)
        shopping_recalculated = shopping.recalculated
        shopping_item_count = shopping.item_count

    cooked = lock_instance(db, household_id, instance_id) if commit else instance
    return CookMealResult(
        instance=cooked,
        total_actual_cost=total_cost,
        cooked_at=cooked.cooked_at or cooked_at,
        issues=tuple(issues),
        shopping_recalculated=shopping_recalculated,
        shopping_item_count=shopping_item_count,
    )
