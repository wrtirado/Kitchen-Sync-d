from datetime import datetime, timezone
import uuid

from sqlalchemy import Select, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import FoodItem
from app.services.categories import get_category
from app.services.units import (
    CanonicalUnitValidation,
    validate_canonical_unit,
)


class FoodItemError(Exception):
    """Base food-item domain error."""


class FoodItemNotFoundError(FoodItemError):
    """Food item does not exist in the given household."""


class FoodItemConflictError(FoodItemError):
    """Food item name already exists for this household."""


class FoodItemValidationError(FoodItemError):
    """Invalid category, unit, or payload for a food item."""

    def __init__(
        self,
        message: str,
        *,
        field: str | None = None,
        code: str | None = None,
        validation: CanonicalUnitValidation | None = None,
    ) -> None:
        super().__init__(message)
        self.field = field
        self.code = code
        self.validation = validation

    def to_error_detail(self) -> dict[str, str] | str:
        if self.validation is not None and not self.validation.ok:
            return self.validation.to_error_detail()
        if self.field:
            return {
                "field": self.field,
                "message": str(self),
                "code": self.code or "invalid",
            }
        return str(self)

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _base_query(household_id: uuid.UUID) -> Select[tuple[FoodItem]]:
    return select(FoodItem).where(FoodItem.household_id == household_id)


def list_food_items(
    db: Session,
    household_id: uuid.UUID,
    *,
    include_inactive: bool = False,
) -> list[FoodItem]:
    statement = _base_query(household_id)
    if not include_inactive:
        statement = statement.where(FoodItem.active.is_(True))
    statement = statement.order_by(FoodItem.name.asc())
    return list(db.scalars(statement).all())


def get_food_item(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
) -> FoodItem | None:
    statement = _base_query(household_id).where(FoodItem.id == food_item_id)
    return db.scalars(statement).first()


def get_food_item_or_raise(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
) -> FoodItem:
    item = get_food_item(db, household_id, food_item_id)
    if item is None:
        raise FoodItemNotFoundError("Food item not found")
    return item


def assert_same_household_category(
    db: Session,
    household_id: uuid.UUID,
    category_id: uuid.UUID,
) -> None:
    category = get_category(db, household_id, category_id)
    if category is None:
        raise FoodItemValidationError(
            "Category must belong to the same household",
            field="category_id",
            code="cross_household_category",
        )


def assert_valid_canonical_unit(unit: str) -> str:
    validation = validate_canonical_unit(unit)
    if not validation.ok:
        raise FoodItemValidationError(
            validation.reason or "Invalid canonical unit",
            field=validation.field,
            code=validation.code,
            validation=validation,
        )
    assert validation.unit is not None
    return validation.unit


def create_food_item(
    db: Session,
    household_id: uuid.UUID,
    *,
    name: str,
    category_id: uuid.UUID,
    canonical_unit: str,
    notes: str | None = None,
    active: bool = True,
    commit: bool = True,
) -> FoodItem:
    cleaned_name = name.strip()
    if not cleaned_name:
        raise FoodItemValidationError(
            "Food item name is required",
            field="name",
            code="required",
        )

    assert_same_household_category(db, household_id, category_id)
    unit_code = assert_valid_canonical_unit(canonical_unit)
    cleaned_notes = notes.strip() if notes is not None else None
    if cleaned_notes == "":
        cleaned_notes = None

    item = FoodItem(
        household_id=household_id,
        name=cleaned_name,
        category_id=category_id,
        canonical_unit=unit_code,
        notes=cleaned_notes,
        active=active,
    )
    db.add(item)
    try:
        if commit:
            db.commit()
        else:
            db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise FoodItemConflictError(
            "A food item with this name already exists in the household"
        ) from exc
    if commit:
        db.refresh(item)
    return item


def update_food_item(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
    *,
    name: str | None = None,
    category_id: uuid.UUID | None = None,
    canonical_unit: str | None = None,
    notes: str | None = None,
    set_notes: bool = False,
    active: bool | None = None,
) -> FoodItem:
    item = get_food_item_or_raise(db, household_id, food_item_id)

    if name is not None:
        cleaned_name = name.strip()
        if not cleaned_name:
            raise FoodItemValidationError(
                "Food item name is required",
                field="name",
                code="required",
            )
        item.name = cleaned_name

    if category_id is not None:
        assert_same_household_category(db, household_id, category_id)
        item.category_id = category_id

    if canonical_unit is not None:
        item.canonical_unit = assert_valid_canonical_unit(canonical_unit)

    if set_notes:
        cleaned_notes = notes.strip() if notes is not None else None
        if cleaned_notes == "":
            cleaned_notes = None
        item.notes = cleaned_notes

    if active is not None:
        item.active = active

    item.updated_at = _utcnow()
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise FoodItemConflictError(
            "A food item with this name already exists in the household"
        ) from exc
    db.refresh(item)
    return item
