"""Meal plan instance cloning, edits, and cancellation. Never writes inventory."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import uuid

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from app.models import Recipe
from app.models.meal_plan import (
    MealPlanIngredient,
    MealPlanInstance,
    MealPlanStatus,
    MealType,
)
from app.schemas.meal_plan import (
    InventoryImpactRead,
    MealPlanIngredientPatch,
    MealPlanInstanceCreate,
    MealPlanInstanceUpdate,
)
from app.services.food_items import get_food_item
from app.services.inventory_aggregates import get_inventory_summary
from app.services.meal_plan_errors import (
    MealPlanNotFoundError,
    MealPlanValidationError,
)
from app.services.messages import QTY_POSITIVE
from app.services.recipes import get_recipe
from app.services.shopping_reconciliation import (
    AllocationSummary,
    AllocationSummaryItem,
    PlannedInstanceContext,
    on_allocation_changed,
)
from app.services.units import (
    IncompatibleUnitError,
    UnknownUnitError,
    convert_units,
    validate_unit_compatibility,
)

MEAL_TYPES = list(MealType)
ZERO = Decimal("0")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _base_query(household_id: uuid.UUID) -> Select[tuple[MealPlanInstance]]:
    return (
        select(MealPlanInstance)
        .options(
            selectinload(MealPlanInstance.ingredients).selectinload(
                MealPlanIngredient.food_item
            ),
            selectinload(MealPlanInstance.cooked_cost),
        )
        .where(MealPlanInstance.household_id == household_id)
    )


def list_instances_for_week(
    db: Session,
    household_id: uuid.UUID,
    week_start: date,
    *,
    include_cancelled: bool = False,
) -> list[MealPlanInstance]:
    week_end = week_start + timedelta(days=6)
    statement = _base_query(household_id).where(
        MealPlanInstance.planned_date >= week_start,
        MealPlanInstance.planned_date <= week_end,
    )
    if not include_cancelled:
        statement = statement.where(
            MealPlanInstance.status != MealPlanStatus.CANCELLED
        )
    statement = statement.order_by(
        MealPlanInstance.planned_date.asc(),
        MealPlanInstance.meal_type.asc(),
        MealPlanInstance.created_at.asc(),
    )
    return list(db.scalars(statement).all())


def get_instance(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
) -> MealPlanInstance | None:
    return db.scalar(
        _base_query(household_id).where(MealPlanInstance.id == instance_id)
    )


def get_instance_or_raise(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
) -> MealPlanInstance:
    instance = get_instance(db, household_id, instance_id)
    if instance is None:
        raise MealPlanNotFoundError("Meal plan instance not found")
    return instance


def _canonical_quantity(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
    quantity: Decimal,
    unit: str,
    *,
    field_prefix: str,
) -> Decimal:
    item = get_food_item(db, household_id, food_item_id)
    if item is None:
        raise MealPlanValidationError(
            "Food item not found",
            field=f"{field_prefix}.food_item_id",
            code="not_found",
        )
    if quantity <= 0:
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
        converted = convert_units(quantity, unit, item.canonical_unit)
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
    return converted


def _assert_editable(instance: MealPlanInstance) -> None:
    if instance.status != MealPlanStatus.PLANNED:
        raise MealPlanValidationError(
            "Only planned instances can be edited",
            field="status",
            code="not_editable",
        )


def _after_clone_ingredient(index: int) -> None:
    """Test hook: integration tests may monkeypatch this to inject failures."""
    return None


def _allocation_summary_for(
    db: Session,
    household_id: uuid.UUID,
    instance: MealPlanInstance,
) -> AllocationSummary:
    items: list[AllocationSummaryItem] = []
    seen: set[uuid.UUID] = set()
    for ingredient in instance.ingredients:
        if ingredient.food_item_id in seen:
            continue
        seen.add(ingredient.food_item_id)
        row = get_inventory_summary(db, household_id, ingredient.food_item_id)
        items.append(
            AllocationSummaryItem(
                food_item_id=row.food_item_id,
                actual=row.actual,
                allocated=row.allocated,
                available=row.available,
                shortfall=row.shortfall,
            )
        )
    return AllocationSummary(household_id=household_id, items=tuple(items))


def _notify_allocation_changed(
    db: Session,
    household_id: uuid.UUID,
    instance: MealPlanInstance,
    operation: str,
) -> None:
    summary = _allocation_summary_for(db, household_id, instance)
    on_allocation_changed(
        summary,
        PlannedInstanceContext(
            instance_id=instance.id,
            recipe_id=instance.recipe_id,
            status=instance.status.value,
            operation=operation,
        ),
        db=db,
    )


def impact_for_food_item(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
) -> InventoryImpactRead:
    row = get_inventory_summary(db, household_id, food_item_id)
    return InventoryImpactRead(
        food_item_id=row.food_item_id,
        food_item_name=row.name,
        canonical_unit=row.canonical_unit,
        actual=row.actual,
        allocated=row.allocated,
        available=row.available,
        shortfall=row.shortfall,
    )


def impacts_for_instance(
    db: Session,
    household_id: uuid.UUID,
    instance: MealPlanInstance,
) -> list[InventoryImpactRead]:
    seen: set[uuid.UUID] = set()
    impacts: list[InventoryImpactRead] = []
    for ingredient in instance.ingredients:
        if ingredient.food_item_id in seen:
            continue
        seen.add(ingredient.food_item_id)
        impacts.append(
            impact_for_food_item(db, household_id, ingredient.food_item_id)
        )
    return impacts


def create_instance_from_template(
    db: Session,
    household_id: uuid.UUID,
    created_by: uuid.UUID,
    payload: MealPlanInstanceCreate,
    *,
    commit: bool = True,
) -> MealPlanInstance:
    recipe = get_recipe(db, household_id, payload.recipe_id)
    if recipe is None:
        raise MealPlanNotFoundError("Recipe not found")
    if not recipe.active:
        raise MealPlanValidationError(
            "Cannot plan from an inactive recipe",
            field="recipe_id",
            code="inactive_recipe",
        )

    try:
        instance = MealPlanInstance(
            household_id=household_id,
            recipe_id=recipe.id,
            planned_date=payload.planned_date,
            meal_type=payload.meal_type,
            name_snapshot=recipe.name,
            status=MealPlanStatus.PLANNED,
            cooked_at=None,
            created_by=created_by,
        )
        db.add(instance)
        db.flush()

        ordered = sorted(recipe.ingredients, key=lambda row: row.sort_order)
        for index, source in enumerate(ordered):
            canonical = _canonical_quantity(
                db,
                household_id,
                source.food_item_id,
                source.quantity,
                source.unit,
                field_prefix=f"ingredients[{index}]",
            )
            snapshot = MealPlanIngredient(
                meal_plan_instance_id=instance.id,
                food_item_id=source.food_item_id,
                quantity=source.quantity,
                unit=source.unit,
                quantity_canonical=canonical,
                notes=source.notes,
                sort_order=source.sort_order,
            )
            db.add(snapshot)
            instance.ingredients.append(snapshot)
            _after_clone_ingredient(index)

        if commit:
            db.commit()
        else:
            db.flush()
    except Exception:
        if commit:
            db.rollback()
        raise

    created = get_instance_or_raise(db, household_id, instance.id)
    _notify_allocation_changed(db, household_id, created, "create")
    return created


def _replace_snapshot_ingredients(
    db: Session,
    household_id: uuid.UUID,
    instance: MealPlanInstance,
    incoming: list[MealPlanIngredientPatch],
) -> None:
    ordered = sorted(incoming, key=lambda row: row.sort_order)
    existing_by_id = {
        ingredient.id: ingredient for ingredient in list(instance.ingredients)
    }
    keep_ids: set[uuid.UUID] = set()
    for index, row in enumerate(ordered):
        canonical = _canonical_quantity(
            db,
            household_id,
            row.food_item_id,
            row.quantity,
            row.unit,
            field_prefix=f"ingredients[{index}]",
        )
        notes = _blank_to_none(row.notes)
        if row.id is not None and row.id in existing_by_id:
            ingredient = existing_by_id[row.id]
            ingredient.food_item_id = row.food_item_id
            ingredient.quantity = row.quantity
            ingredient.unit = row.unit
            ingredient.quantity_canonical = canonical
            ingredient.notes = notes
            ingredient.sort_order = row.sort_order
            keep_ids.add(row.id)
        else:
            ingredient = MealPlanIngredient(
                meal_plan_instance_id=instance.id,
                food_item_id=row.food_item_id,
                quantity=row.quantity,
                unit=row.unit,
                quantity_canonical=canonical,
                notes=notes,
                sort_order=row.sort_order,
            )
            db.add(ingredient)
            instance.ingredients.append(ingredient)

    for ingredient in list(instance.ingredients):
        if ingredient.id in existing_by_id and ingredient.id not in keep_ids:
            instance.ingredients.remove(ingredient)
            db.delete(ingredient)


def update_instance(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
    payload: MealPlanInstanceUpdate,
    *,
    commit: bool = True,
) -> MealPlanInstance:
    instance = get_instance_or_raise(db, household_id, instance_id)
    _assert_editable(instance)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise MealPlanValidationError(
            "No fields provided to update",
            field=None,
            code="empty",
        )

    try:
        if "planned_date" in updates and payload.planned_date is not None:
            instance.planned_date = payload.planned_date
        if "meal_type" in updates and payload.meal_type is not None:
            instance.meal_type = payload.meal_type
        instance.updated_at = _utcnow()
        if "ingredients" in updates and payload.ingredients is not None:
            _replace_snapshot_ingredients(
                db, household_id, instance, payload.ingredients
            )
        if commit:
            db.commit()
        else:
            db.flush()
    except Exception:
        if commit:
            db.rollback()
        raise

    updated = get_instance_or_raise(db, household_id, instance.id)
    _notify_allocation_changed(db, household_id, updated, "edit")
    return updated


def update_meal_plan_ingredient(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
    ingredient_patch: MealPlanIngredientPatch,
    *,
    commit: bool = True,
) -> MealPlanInstance:
    instance = get_instance_or_raise(db, household_id, instance_id)
    _assert_editable(instance)
    existing = [
        MealPlanIngredientPatch(
            id=row.id,
            food_item_id=row.food_item_id,
            quantity=row.quantity,
            unit=row.unit,
            notes=row.notes,
            sort_order=row.sort_order,
        )
        for row in sorted(instance.ingredients, key=lambda item: item.sort_order)
    ]
    if ingredient_patch.id is None:
        existing.append(ingredient_patch)
    else:
        replaced = False
        for index, row in enumerate(existing):
            if row.id == ingredient_patch.id:
                existing[index] = ingredient_patch
                replaced = True
                break
        if not replaced:
            raise MealPlanNotFoundError("Planned ingredient not found")
    return update_instance(
        db,
        household_id,
        instance_id,
        MealPlanInstanceUpdate(ingredients=existing),
        commit=commit,
    )


def cancel_instance(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
    *,
    commit: bool = True,
) -> MealPlanInstance:
    instance = get_instance_or_raise(db, household_id, instance_id)
    if instance.status == MealPlanStatus.COOKED:
        raise MealPlanValidationError(
            "Cooked instances cannot be cancelled",
            field="status",
            code="not_cancellable",
        )
    instance.status = MealPlanStatus.CANCELLED
    instance.cooked_at = None
    instance.updated_at = _utcnow()
    if commit:
        db.commit()
    else:
        db.flush()
    cancelled = get_instance_or_raise(db, household_id, instance.id)
    _notify_allocation_changed(db, household_id, cancelled, "cancel")
    return cancelled


def hard_delete_instance(
    db: Session,
    household_id: uuid.UUID,
    instance_id: uuid.UUID,
    *,
    commit: bool = True,
) -> MealPlanInstance:
    instance = get_instance_or_raise(db, household_id, instance_id)
    if instance.status != MealPlanStatus.PLANNED:
        raise MealPlanValidationError(
            "Hard delete is only allowed for planned (draft) instances",
            field="status",
            code="not_draft",
        )
    snapshot = get_instance_or_raise(db, household_id, instance.id)
    food_item_ids = [row.food_item_id for row in snapshot.ingredients]
    recipe_id = snapshot.recipe_id
    db.delete(instance)
    if commit:
        db.commit()
    else:
        db.flush()
    items: list[AllocationSummaryItem] = []
    seen: set[uuid.UUID] = set()
    for food_item_id in food_item_ids:
        if food_item_id in seen:
            continue
        seen.add(food_item_id)
        row = get_inventory_summary(db, household_id, food_item_id)
        items.append(
            AllocationSummaryItem(
                food_item_id=row.food_item_id,
                actual=row.actual,
                allocated=row.allocated,
                available=row.available,
                shortfall=row.shortfall,
            )
        )
    on_allocation_changed(
        AllocationSummary(household_id=household_id, items=tuple(items)),
        PlannedInstanceContext(
            instance_id=instance_id,
            recipe_id=recipe_id,
            status=MealPlanStatus.CANCELLED.value,
            operation="hard_delete",
        ),
        db=db,
    )
    return snapshot


def week_inventory_impact(
    db: Session,
    household_id: uuid.UUID,
    instances: list[MealPlanInstance],
) -> list[InventoryImpactRead]:
    seen: set[uuid.UUID] = set()
    impacts: list[InventoryImpactRead] = []
    for instance in instances:
        if instance.status != MealPlanStatus.PLANNED:
            continue
        for ingredient in instance.ingredients:
            if ingredient.food_item_id in seen:
                continue
            seen.add(ingredient.food_item_id)
            impacts.append(
                impact_for_food_item(db, household_id, ingredient.food_item_id)
            )
    impacts.sort(key=lambda row: row.food_item_name.lower())
    return impacts
