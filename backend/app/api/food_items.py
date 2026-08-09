import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.food_item import FoodItemCreate, FoodItemRead, FoodItemUpdate
from app.services.food_items import (
    FoodItemConflictError,
    FoodItemNotFoundError,
    FoodItemValidationError,
    create_food_item,
    get_food_item_or_raise,
    list_food_items,
    update_food_item,
)

router = APIRouter(prefix="/food-items", tags=["food-items"])


@router.get("", response_model=list[FoodItemRead])
def get_food_items(
    include_inactive: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FoodItemRead]:
    items = list_food_items(
        db,
        current_user.household_id,
        include_inactive=include_inactive,
    )
    return [FoodItemRead.model_validate(item) for item in items]


@router.post(
    "",
    response_model=FoodItemRead,
    status_code=status.HTTP_201_CREATED,
)
def post_food_item(
    payload: FoodItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FoodItemRead:
    try:
        item = create_food_item(
            db,
            current_user.household_id,
            name=payload.name,
            category_id=payload.category_id,
            canonical_unit=payload.canonical_unit,
            notes=payload.notes,
            active=payload.active,
        )
    except FoodItemValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.to_error_detail(),
        ) from exc
    except FoodItemConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return FoodItemRead.model_validate(item)


@router.get("/{food_item_id}", response_model=FoodItemRead)
def get_food_item_by_id(
    food_item_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FoodItemRead:
    try:
        item = get_food_item_or_raise(
            db,
            current_user.household_id,
            food_item_id,
        )
    except FoodItemNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return FoodItemRead.model_validate(item)


@router.patch("/{food_item_id}", response_model=FoodItemRead)
def patch_food_item(
    food_item_id: uuid.UUID,
    payload: FoodItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FoodItemRead:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided to update",
        )

    try:
        item = update_food_item(
            db,
            current_user.household_id,
            food_item_id,
            name=updates.get("name"),
            category_id=updates.get("category_id"),
            canonical_unit=updates.get("canonical_unit"),
            notes=updates.get("notes"),
            set_notes="notes" in updates,
            active=updates.get("active"),
        )
    except FoodItemNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except FoodItemValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.to_error_detail(),
        ) from exc
    except FoodItemConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return FoodItemRead.model_validate(item)
