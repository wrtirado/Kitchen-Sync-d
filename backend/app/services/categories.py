from datetime import datetime, timezone
import uuid

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import FoodCategory


class CategoryError(Exception):
    """Base category domain error."""


class CategoryNotFoundError(CategoryError):
    """Category does not exist in the given household."""


class CategoryConflictError(CategoryError):
    """Category name already exists for this household."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _base_query(household_id: uuid.UUID) -> Select[tuple[FoodCategory]]:
    return select(FoodCategory).where(FoodCategory.household_id == household_id)


def list_categories(
    db: Session,
    household_id: uuid.UUID,
    *,
    include_inactive: bool = False,
) -> list[FoodCategory]:
    statement = _base_query(household_id)
    if not include_inactive:
        statement = statement.where(FoodCategory.active.is_(True))
    statement = statement.order_by(
        FoodCategory.sort_order.asc(),
        FoodCategory.name.asc(),
    )
    return list(db.scalars(statement).all())


def get_category(
    db: Session,
    household_id: uuid.UUID,
    category_id: uuid.UUID,
) -> FoodCategory | None:
    statement = _base_query(household_id).where(FoodCategory.id == category_id)
    return db.scalars(statement).first()


def get_category_by_name(
    db: Session,
    household_id: uuid.UUID,
    name: str,
) -> FoodCategory | None:
    statement = _base_query(household_id).where(FoodCategory.name == name.strip())
    return db.scalars(statement).first()


def get_category_or_raise(
    db: Session,
    household_id: uuid.UUID,
    category_id: uuid.UUID,
) -> FoodCategory:
    category = get_category(db, household_id, category_id)
    if category is None:
        raise CategoryNotFoundError("Category not found")
    return category


def _next_sort_order(db: Session, household_id: uuid.UUID) -> int:
    current_max = db.scalar(
        select(func.max(FoodCategory.sort_order)).where(
            FoodCategory.household_id == household_id
        )
    )
    return 0 if current_max is None else int(current_max) + 1


def create_category(
    db: Session,
    household_id: uuid.UUID,
    *,
    name: str,
    sort_order: int | None = None,
    active: bool = True,
    commit: bool = True,
) -> FoodCategory:
    cleaned_name = name.strip()
    if not cleaned_name:
        raise CategoryConflictError("Category name is required")

    category = FoodCategory(
        household_id=household_id,
        name=cleaned_name,
        sort_order=(
            sort_order
            if sort_order is not None
            else _next_sort_order(db, household_id)
        ),
        active=active,
    )
    db.add(category)
    if commit:
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise CategoryConflictError(
                "A category with this name already exists in the household"
            ) from exc
        db.refresh(category)
    else:
        try:
            db.flush()
        except IntegrityError as exc:
            db.rollback()
            raise CategoryConflictError(
                "A category with this name already exists in the household"
            ) from exc
    return category


def update_category(
    db: Session,
    household_id: uuid.UUID,
    category_id: uuid.UUID,
    *,
    name: str | None = None,
    sort_order: int | None = None,
    active: bool | None = None,
) -> FoodCategory:
    category = get_category_or_raise(db, household_id, category_id)

    if name is not None:
        cleaned_name = name.strip()
        if not cleaned_name:
            raise CategoryConflictError("Category name is required")
        category.name = cleaned_name
    if sort_order is not None:
        category.sort_order = sort_order
    if active is not None:
        category.active = active

    category.updated_at = _utcnow()
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise CategoryConflictError(
            "A category with this name already exists in the household"
        ) from exc
    db.refresh(category)
    return category
