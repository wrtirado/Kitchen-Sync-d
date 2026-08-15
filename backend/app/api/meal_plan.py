from datetime import date, timedelta
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.models.meal_plan import MealPlanIngredient, MealType
from app.schemas.cook import (
    CookIngredientIn,
    CookIssueRead,
    CookLotBreakdownRead,
    CookMealRequest,
    CookMealResponse,
    CookedLotEventRead,
    CookedMealHistoryDetail,
    CookedMealHistoryListResponse,
    CookedMealHistorySummary,
    CorrectMealRequest,
    CorrectMealResponse,
    IngredientDeficiencyRead,
    ShoppingRecalcSummary,
)
from app.schemas.meal_plan import (
    MealPlanDayRead,
    MealPlanDeleteResponse,
    MealPlanIngredientRead,
    MealPlanInstanceCreate,
    MealPlanInstanceRead,
    MealPlanInstanceSummary,
    MealPlanInstanceUpdate,
    MealPlanWeekResponse,
)
from app.services.cook_meal import AdjustedIngredient, cook_meal
from app.services.cooked_history import (
    actual_quantities,
    cost_total,
    get_cooked_instance,
    list_cooked_instances,
    lot_breakdown_for_instance,
)
from app.services.correct_meal import cook_related_transactions, correct_cooked_meal
from app.services.inventory_errors import InsufficientInventoryError
from app.services.meal_plan import (
    MEAL_TYPES,
    cancel_instance,
    create_instance_from_template,
    get_instance_or_raise,
    hard_delete_instance,
    impact_for_food_item,
    impacts_for_instance,
    list_instances_for_week,
    update_instance,
    week_inventory_impact,
)
from app.services.household_budget import instance_cost_map, week_budget_summary
from app.services.meal_plan_errors import (
    MealPlanForbiddenError,
    MealPlanNotFoundError,
    MealPlanValidationError,
)

router = APIRouter(prefix="/meal-plan", tags=["meal-plan"])


def _http_for_meal_plan_error(exc: Exception) -> HTTPException:
    if isinstance(exc, MealPlanNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, MealPlanForbiddenError):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    if isinstance(exc, InsufficientInventoryError):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "field": "ingredients",
                "message": str(exc),
                "code": "insufficient_inventory",
                "shortfall": format(exc.shortfall, "f"),
                "deficiencies": exc.deficiencies,
            },
        )
    if isinstance(exc, MealPlanValidationError):
        code = status.HTTP_409_CONFLICT if exc.code in {
            "not_cookable",
            "not_correctable",
        } else status.HTTP_400_BAD_REQUEST
        return HTTPException(
            status_code=code,
            detail=exc.to_error_detail(),
        )
    raise exc


def _ingredient_read(db, household_id: uuid.UUID, ingredient: MealPlanIngredient):
    item = ingredient.food_item
    impact = impact_for_food_item(db, household_id, ingredient.food_item_id)
    return MealPlanIngredientRead(
        id=ingredient.id,
        meal_plan_instance_id=ingredient.meal_plan_instance_id,
        food_item_id=ingredient.food_item_id,
        food_item_name=item.name if item is not None else "",
        canonical_unit=item.canonical_unit if item is not None else "",
        quantity=ingredient.quantity,
        unit=ingredient.unit,
        quantity_canonical=ingredient.quantity_canonical,
        notes=ingredient.notes,
        sort_order=ingredient.sort_order,
        actual=impact.actual,
        allocated=impact.allocated,
        available=impact.available,
        shortfall=impact.shortfall,
    )


def _instance_summary(
    db,
    household_id: uuid.UUID,
    instance,
    *,
    estimated_cost=None,
    actual_cost=None,
) -> MealPlanInstanceSummary:
    ingredients = sorted(instance.ingredients, key=lambda row: row.sort_order)
    return MealPlanInstanceSummary(
        id=instance.id,
        household_id=instance.household_id,
        recipe_id=instance.recipe_id,
        planned_date=instance.planned_date,
        meal_type=instance.meal_type,
        name_snapshot=instance.name_snapshot,
        status=instance.status,
        cooked_at=instance.cooked_at,
        created_by=instance.created_by,
        created_at=instance.created_at,
        updated_at=instance.updated_at,
        ingredient_count=len(ingredients),
        impact=impacts_for_instance(db, household_id, instance),
        estimated_cost=estimated_cost,
        actual_cost=actual_cost,
    )


def _instance_read(db, household_id: uuid.UUID, instance) -> MealPlanInstanceRead:
    costs = instance_cost_map(db, household_id, [instance])
    estimated, actual = costs.get(instance.id, (None, None))
    summary = _instance_summary(
        db,
        household_id,
        instance,
        estimated_cost=estimated,
        actual_cost=actual,
    )
    ingredients = sorted(instance.ingredients, key=lambda row: row.sort_order)
    return MealPlanInstanceRead(
        **summary.model_dump(),
        ingredients=[
            _ingredient_read(db, household_id, row) for row in ingredients
        ],
    )


def _week_response(
    db,
    household_id: uuid.UUID,
    week_start: date,
    *,
    include_cancelled: bool = False,
) -> MealPlanWeekResponse:
    week_end = week_start + timedelta(days=6)
    instances = list_instances_for_week(
        db,
        household_id,
        week_start,
        include_cancelled=include_cancelled,
    )
    costs = instance_cost_map(db, household_id, instances)
    days: list[MealPlanDayRead] = []
    for offset in range(7):
        day = week_start + timedelta(days=offset)
        meals: dict[MealType, list[MealPlanInstanceSummary]] = {
            meal_type: [] for meal_type in MEAL_TYPES
        }
        for instance in instances:
            if instance.planned_date == day:
                estimated, actual = costs.get(instance.id, (None, None))
                meals[instance.meal_type].append(
                    _instance_summary(
                        db,
                        household_id,
                        instance,
                        estimated_cost=estimated,
                        actual_cost=actual,
                    )
                )
        days.append(MealPlanDayRead(date=day, meals=meals))
    return MealPlanWeekResponse(
        week_start=week_start,
        week_end=week_end,
        meal_types=MEAL_TYPES,
        days=days,
        inventory_impact=week_inventory_impact(db, household_id, instances),
        budget=week_budget_summary(db, household_id, instances, costs),
    )


@router.get("", response_model=MealPlanWeekResponse)
def get_meal_plan_week(
    week: date = Query(..., description="Week start date (YYYY-MM-DD)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MealPlanWeekResponse:
    return _week_response(db, current_user.household_id, week)


@router.post(
    "/instances",
    response_model=MealPlanInstanceRead,
    status_code=status.HTTP_201_CREATED,
)
def post_meal_plan_instance(
    payload: MealPlanInstanceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MealPlanInstanceRead:
    try:
        instance = create_instance_from_template(
            db,
            current_user.household_id,
            current_user.id,
            payload,
        )
    except (MealPlanValidationError, MealPlanNotFoundError, MealPlanForbiddenError) as exc:
        raise _http_for_meal_plan_error(exc) from exc
    return _instance_read(db, current_user.household_id, instance)


@router.get("/instances/{instance_id}", response_model=MealPlanInstanceRead)
def get_meal_plan_instance(
    instance_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MealPlanInstanceRead:
    try:
        instance = get_instance_or_raise(
            db, current_user.household_id, instance_id
        )
    except MealPlanNotFoundError as exc:
        raise _http_for_meal_plan_error(exc) from exc
    return _instance_read(db, current_user.household_id, instance)


@router.patch("/instances/{instance_id}", response_model=MealPlanInstanceRead)
def patch_meal_plan_instance(
    instance_id: uuid.UUID,
    payload: MealPlanInstanceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MealPlanInstanceRead:
    try:
        instance = update_instance(
            db, current_user.household_id, instance_id, payload
        )
    except (MealPlanValidationError, MealPlanNotFoundError, MealPlanForbiddenError) as exc:
        raise _http_for_meal_plan_error(exc) from exc
    return _instance_read(db, current_user.household_id, instance)


@router.delete("/instances/{instance_id}", response_model=MealPlanDeleteResponse)
def delete_meal_plan_instance(
    instance_id: uuid.UUID,
    hard: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MealPlanDeleteResponse:
    household_id = current_user.household_id
    try:
        if hard:
            instance = hard_delete_instance(db, household_id, instance_id)
            week = _week_response(db, household_id, instance.planned_date)
            return MealPlanDeleteResponse(
                instance=None,
                deleted=True,
                mode="hard_deleted",
                week=week,
            )
        instance = cancel_instance(db, household_id, instance_id)
    except (MealPlanValidationError, MealPlanNotFoundError, MealPlanForbiddenError) as exc:
        raise _http_for_meal_plan_error(exc) from exc
    week = _week_response(db, household_id, instance.planned_date)
    return MealPlanDeleteResponse(
        instance=_instance_read(db, household_id, instance),
        deleted=False,
        mode="cancelled",
        week=week,
    )


def _adjusted(payload: list[CookIngredientIn] | None) -> list[AdjustedIngredient] | None:
    if payload is None:
        return None
    return [
        AdjustedIngredient(
            food_item_id=row.food_item_id,
            quantity=row.quantity,
            unit=row.unit,
        )
        for row in payload
    ]


def _issue_reads(issues) -> list[CookIssueRead]:
    return [
        CookIssueRead(
            food_item_id=issue.food_item_id,
            food_item_name=issue.food_item_name,
            quantity=issue.quantity,
            unit=issue.unit,
            quantity_canonical=issue.quantity_canonical,
            canonical_unit=issue.canonical_unit,
            cost=issue.cost,
            lots=[
                CookLotBreakdownRead(
                    lot_id=lot_id,
                    quantity_consumed=qty,
                    cost_consumed=cost,
                )
                for lot_id, qty, cost in issue.lots
            ],
        )
        for issue in issues
    ]


@router.get("/cooked", response_model=CookedMealHistoryListResponse)
def get_cooked_meals(
    cooked_from: date | None = Query(default=None),
    cooked_to: date | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CookedMealHistoryListResponse:
    instances = list_cooked_instances(
        db,
        current_user.household_id,
        cooked_from=cooked_from,
        cooked_to=cooked_to,
    )
    return CookedMealHistoryListResponse(
        items=[
            CookedMealHistorySummary(
                id=instance.id,
                name_snapshot=instance.name_snapshot,
                planned_date=instance.planned_date,
                cooked_at=instance.cooked_at,
                total_actual_cost=cost_total(instance),
                ingredient_count=len(instance.ingredients),
            )
            for instance in instances
        ]
    )


@router.get("/cooked/{instance_id}", response_model=CookedMealHistoryDetail)
def get_cooked_meal_detail(
    instance_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CookedMealHistoryDetail:
    try:
        instance = get_cooked_instance(
            db, current_user.household_id, instance_id
        )
    except MealPlanNotFoundError as exc:
        raise _http_for_meal_plan_error(exc) from exc
    events = lot_breakdown_for_instance(db, current_user.household_id, instance)
    txs = cook_related_transactions(db, instance.id)
    actual = actual_quantities(txs)
    return CookedMealHistoryDetail(
        instance=_instance_read(db, current_user.household_id, instance),
        total_actual_cost=cost_total(instance),
        lot_events=[CookedLotEventRead(**row) for row in events],
        actual_quantities={str(key): value for key, value in actual.items()},
    )


@router.post(
    "/instances/{instance_id}/cook",
    response_model=CookMealResponse,
)
def post_cook_meal(
    instance_id: uuid.UUID,
    payload: CookMealRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CookMealResponse:
    body = payload or CookMealRequest()
    try:
        result = cook_meal(
            db,
            current_user.household_id,
            instance_id,
            current_user.id,
            _adjusted(body.ingredients),
        )
    except (
        MealPlanValidationError,
        MealPlanNotFoundError,
        MealPlanForbiddenError,
        InsufficientInventoryError,
    ) as exc:
        raise _http_for_meal_plan_error(exc) from exc
    return CookMealResponse(
        instance=_instance_read(db, current_user.household_id, result.instance),
        cooked_at=result.cooked_at,
        total_actual_cost=result.total_actual_cost,
        issues=_issue_reads(result.issues),
        shopping=ShoppingRecalcSummary(
            recalculated=result.shopping_recalculated,
            item_count=result.shopping_item_count,
        ),
    )


@router.post(
    "/instances/{instance_id}/correct",
    response_model=CorrectMealResponse,
)
def post_correct_meal(
    instance_id: uuid.UUID,
    payload: CorrectMealRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CorrectMealResponse:
    try:
        result = correct_cooked_meal(
            db,
            current_user.household_id,
            instance_id,
            current_user.id,
            _adjusted(payload.ingredients) or [],
        )
        instance = get_instance_or_raise(
            db, current_user.household_id, instance_id
        )
    except (
        MealPlanValidationError,
        MealPlanNotFoundError,
        MealPlanForbiddenError,
        InsufficientInventoryError,
    ) as exc:
        raise _http_for_meal_plan_error(exc) from exc
    return CorrectMealResponse(
        instance_id=result.instance_id,
        correction_id=result.correction_id,
        total_actual_cost=result.total_actual_cost,
        issues=_issue_reads(result.issues),
        shopping=ShoppingRecalcSummary(
            recalculated=result.shopping_recalculated,
            item_count=result.shopping_item_count,
        ),
        inventory_changed=result.inventory_changed,
        instance=_instance_read(db, current_user.household_id, instance),
    )
