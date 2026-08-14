"""Auditable cooked-meal corrections via compensating inventory transactions."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import InventoryLot, InventoryTransaction, MealCorrection
from app.models.meal_plan import MealPlanStatus
from app.services.cook_meal import (
    SOURCE_COOK_ISSUE,
    AdjustedIngredient,
    IngredientIssueDetail,
    apply_fifo_issue,
    lock_instance,
    restore_lot_quantity,
    upsert_cooked_cost,
)
from app.services.fifo import consume_inventory
from app.services.food_items import get_food_item
from app.services.inventory_aggregates import get_inventory_summary
from app.services.inventory_errors import InsufficientInventoryError
from app.services.meal_plan_errors import MealPlanValidationError
from app.services.messages import QTY_POSITIVE
from app.services.units import convert_units, validate_unit_compatibility


TXN_COOK_CORRECTION = "cook_correction"
SOURCE_COOK_CORRECTION = "cook_correction"
ZERO = Decimal("0")


@dataclass(frozen=True, slots=True)
class CorrectMealResult:
    instance_id: uuid.UUID
    correction_id: uuid.UUID | None
    total_actual_cost: Decimal
    issues: tuple[IngredientIssueDetail, ...]
    shopping_recalculated: bool
    shopping_item_count: int
    inventory_changed: bool


def _as_decimal(value: object) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _canonical(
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
    converted = convert_units(qty, unit, item.canonical_unit)
    return converted, item.canonical_unit, item.name


def _correction_ids_for_instance(
    db: Session,
    instance_id: uuid.UUID,
) -> list[uuid.UUID]:
    return list(
        db.scalars(
            select(MealCorrection.id).where(
                MealCorrection.meal_plan_instance_id == instance_id
            )
        ).all()
    )


def cook_related_transactions(
    db: Session,
    instance_id: uuid.UUID,
) -> list[InventoryTransaction]:
    correction_ids = _correction_ids_for_instance(db, instance_id)
    source_ids = [instance_id, *correction_ids]
    return list(
        db.scalars(
            select(InventoryTransaction)
            .where(
                InventoryTransaction.source_id.in_(source_ids),
                InventoryTransaction.source_type.in_(
                    [SOURCE_COOK_ISSUE, SOURCE_COOK_CORRECTION]
                ),
            )
            .order_by(InventoryTransaction.created_at.asc(), InventoryTransaction.id.asc())
        ).all()
    )


def net_issued_by_lot(
    transactions: list[InventoryTransaction],
) -> dict[uuid.UUID, tuple[uuid.UUID, Decimal, Decimal]]:
    """lot_id -> (food_item_id, net_qty_issued, net_cost_issued)."""
    nets: dict[uuid.UUID, tuple[uuid.UUID, Decimal, Decimal]] = {}
    for tx in transactions:
        qty_issued = -_as_decimal(tx.quantity_delta)
        cost_issued = -_as_decimal(tx.cost_delta)
        current = nets.get(tx.inventory_lot_id)
        if current is None:
            nets[tx.inventory_lot_id] = (tx.food_item_id, qty_issued, cost_issued)
        else:
            nets[tx.inventory_lot_id] = (
                tx.food_item_id,
                current[1] + qty_issued,
                current[2] + cost_issued,
            )
    return {
        lot_id: values
        for lot_id, values in nets.items()
        if values[1] > 0
    }


def net_cost(transactions: list[InventoryTransaction]) -> Decimal:
    total = ZERO
    for tx in transactions:
        total += -_as_decimal(tx.cost_delta)
    return total


def _qty_state(
    db: Session,
    household_id: uuid.UUID,
    transactions: list[InventoryTransaction],
) -> dict[str, dict]:
    by_item: dict[uuid.UUID, Decimal] = {}
    names: dict[uuid.UUID, str] = {}
    units: dict[uuid.UUID, str] = {}
    for tx in transactions:
        by_item[tx.food_item_id] = by_item.get(tx.food_item_id, ZERO) + (
            -_as_decimal(tx.quantity_delta)
        )
        if tx.food_item_id not in names:
            item = get_food_item(db, household_id, tx.food_item_id)
            names[tx.food_item_id] = item.name if item is not None else ""
            units[tx.food_item_id] = item.canonical_unit if item is not None else ""
    return {
        str(food_item_id): {
            "food_item_id": str(food_item_id),
            "food_item_name": names.get(food_item_id, ""),
            "quantity_canonical": format(qty, "f"),
            "unit": units.get(food_item_id, ""),
        }
        for food_item_id, qty in by_item.items()
        if qty != 0
    }


def correct_cooked_meal(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
    actor_id: uuid.UUID,
    corrected_ingredients: list[AdjustedIngredient],
    *,
    commit: bool = True,
) -> CorrectMealResult:
    try:
        instance = lock_instance(db, household_id, instance_id)
        if instance.status != MealPlanStatus.COOKED:
            raise MealPlanValidationError(
                "Only cooked instances can be corrected",
                field="status",
                code="not_correctable",
            )
        if not corrected_ingredients:
            raise MealPlanValidationError(
                "At least one ingredient is required",
                field="ingredients",
                code="empty",
            )

        existing_txs = cook_related_transactions(db, instance.id)
        before_cost = net_cost(existing_txs)
        before_state = _qty_state(db, household_id, existing_txs)

        desired: dict[uuid.UUID, tuple[AdjustedIngredient, Decimal, str, str]] = {}
        for index, row in enumerate(corrected_ingredients):
            canonical, canonical_unit, name = _canonical(
                db,
                household_id,
                row.food_item_id,
                row.quantity,
                row.unit,
                field_prefix=f"ingredients[{index}]",
            )
            desired[row.food_item_id] = (row, canonical, canonical_unit, name)

        after_preview = {
            str(food_item_id): {
                "food_item_id": str(food_item_id),
                "food_item_name": name,
                "quantity_canonical": format(canonical, "f"),
                "unit": canonical_unit,
            }
            for food_item_id, (_row, canonical, canonical_unit, name) in desired.items()
        }
        before_qty = {
            uuid.UUID(key): _as_decimal(value["quantity_canonical"])
            for key, value in before_state.items()
        }
        after_qty = {
            food_item_id: canonical
            for food_item_id, (_row, canonical, _unit, _name) in desired.items()
        }
        inventory_changed = before_qty != after_qty
        if not inventory_changed:
            if commit:
                db.commit()
            return CorrectMealResult(
                instance_id=instance.id,
                correction_id=None,
                total_actual_cost=before_cost,
                issues=(),
                shopping_recalculated=False,
                shopping_item_count=0,
                inventory_changed=False,
            )

        correction = MealCorrection(
            household_id=household_id,
            meal_plan_instance_id=instance.id,
            created_by=actor_id,
            before_state=before_state,
            after_state=after_preview,
            total_actual_cost_before=before_cost,
            total_actual_cost_after=before_cost,
        )
        db.add(correction)
        db.flush()

        nets = net_issued_by_lot(existing_txs)
        lots_by_id = {
            lot.id: lot
            for lot in db.scalars(
                select(InventoryLot)
                .where(InventoryLot.id.in_(list(nets.keys()) or [uuid.uuid4()]))
                .with_for_update()
            ).all()
        }
        for lot_id, (food_item_id, qty, cost) in nets.items():
            lot = lots_by_id[lot_id]
            restore_lot_quantity(
                db,
                household_id,
                actor_id,
                food_item_id,
                lot,
                qty,
                cost,
                transaction_type=TXN_COOK_CORRECTION,
                source_type=SOURCE_COOK_CORRECTION,
                source_id=correction.id,
                reason="reversal",
            )
        db.flush()

        issues: list[IngredientIssueDetail] = []
        deficiencies: list[dict] = []
        total_short = ZERO
        planned: list[tuple[AdjustedIngredient, Decimal, str, str]] = []
        fifo_by_item: dict[uuid.UUID, object] = {}
        for row, canonical, canonical_unit, name in desired.values():
            try:
                fifo = consume_inventory(
                    db,
                    household_id,
                    row.food_item_id,
                    canonical,
                    canonical_unit=canonical_unit,
                )
            except InsufficientInventoryError as exc:
                total_short += exc.shortfall
                summary = get_inventory_summary(db, household_id, row.food_item_id)
                deficiencies.append(
                    {
                        "food_item_id": str(row.food_item_id),
                        "food_item_name": name,
                        "requested": format(canonical, "f"),
                        "available": format(summary.actual, "f"),
                        "shortfall": format(exc.shortfall, "f"),
                        "unit": canonical_unit,
                    }
                )
                continue
            fifo_by_item[row.food_item_id] = fifo
            planned.append((row, canonical, canonical_unit, name))

        if deficiencies:
            raise InsufficientInventoryError(total_short, deficiencies=deficiencies)

        total_cost = ZERO
        for row, canonical, canonical_unit, name in planned:
            fifo = fifo_by_item[row.food_item_id]
            apply_fifo_issue(
                db,
                household_id,
                actor_id,
                row.food_item_id,
                fifo,
                transaction_type=TXN_COOK_CORRECTION,
                source_type=SOURCE_COOK_CORRECTION,
                source_id=correction.id,
                reason="reissue",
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

        correction.total_actual_cost_after = total_cost
        correction.after_state = after_preview
        upsert_cooked_cost(
            db,
            household_id,
            instance,
            total_cost,
            finalized_at=instance.cooked_at or correction.created_at,
        )
        instance.status = MealPlanStatus.COOKED
        instance.updated_at = correction.created_at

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
    if commit and inventory_changed:
        from app.services.shopping_reconciliation import recompute_after_correction

        shopping = recompute_after_correction(
            db, household_id, instance_id, inventory_changed=True
        )
        shopping_recalculated = shopping.recalculated
        shopping_item_count = shopping.item_count

    return CorrectMealResult(
        instance_id=instance_id,
        correction_id=correction.id,
        total_actual_cost=total_cost,
        issues=tuple(issues),
        shopping_recalculated=shopping_recalculated,
        shopping_item_count=shopping_item_count,
        inventory_changed=True,
    )
