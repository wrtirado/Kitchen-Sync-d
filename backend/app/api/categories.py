import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.category import (
    FoodCategoryCreate,
    FoodCategoryRead,
    FoodCategoryUpdate,
)
from app.services.categories import (
    CategoryConflictError,
    CategoryNotFoundError,
    create_category,
    get_category_or_raise,
    list_categories,
    update_category,
)

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[FoodCategoryRead])
def get_categories(
    include_inactive: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FoodCategoryRead]:
    categories = list_categories(
        db,
        current_user.household_id,
        include_inactive=include_inactive,
    )
    return [FoodCategoryRead.model_validate(category) for category in categories]


@router.post(
    "",
    response_model=FoodCategoryRead,
    status_code=status.HTTP_201_CREATED,
)
def post_category(
    payload: FoodCategoryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FoodCategoryRead:
    try:
        category = create_category(
            db,
            current_user.household_id,
            name=payload.name,
            sort_order=payload.sort_order,
            active=payload.active,
        )
    except CategoryConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return FoodCategoryRead.model_validate(category)


@router.get("/{category_id}", response_model=FoodCategoryRead)
def get_category_by_id(
    category_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FoodCategoryRead:
    try:
        category = get_category_or_raise(
            db,
            current_user.household_id,
            category_id,
        )
    except CategoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return FoodCategoryRead.model_validate(category)


@router.patch("/{category_id}", response_model=FoodCategoryRead)
def patch_category(
    category_id: uuid.UUID,
    payload: FoodCategoryUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FoodCategoryRead:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided to update",
        )

    try:
        category = update_category(
            db,
            current_user.household_id,
            category_id,
            name=updates.get("name"),
            sort_order=updates.get("sort_order"),
            active=updates.get("active"),
        )
    except CategoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except CategoryConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return FoodCategoryRead.model_validate(category)
