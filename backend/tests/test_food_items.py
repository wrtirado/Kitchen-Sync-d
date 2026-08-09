import uuid

import pytest

from app.db.session import SessionLocal
from app.services.categories import create_category, list_categories
from app.services.food_items import (
    FoodItemConflictError,
    FoodItemNotFoundError,
    FoodItemValidationError,
    create_food_item,
    get_food_item,
    list_food_items,
    update_food_item,
)
from app.services.household_seed import create_household


def test_create_food_item_with_valid_category_and_unit() -> None:
    db = SessionLocal()
    try:
        household = create_household(db, f"Food Home {uuid.uuid4()}")
        produce = next(c for c in list_categories(db, household.id) if c.name == "Produce")

        item = create_food_item(
            db,
            household.id,
            name="Chicken Breast",
            category_id=produce.id,
            canonical_unit="lb",
            notes="Boneless",
        )
        assert item.household_id == household.id
        assert item.category_id == produce.id
        assert item.canonical_unit == "lb"
        assert item.notes == "Boneless"
        assert item.active is True
        assert item.created_at is not None
        assert item.updated_at is not None
    finally:
        db.rollback()
        db.close()


def test_rejects_cross_household_category_and_bad_unit() -> None:
    db = SessionLocal()
    try:
        household_a = create_household(db, f"A {uuid.uuid4()}")
        household_b = create_household(db, f"B {uuid.uuid4()}")
        category_b = list_categories(db, household_b.id)[0]

        with pytest.raises(FoodItemValidationError):
            create_food_item(
                db,
                household_a.id,
                name="Milk",
                category_id=category_b.id,
                canonical_unit="fl_oz",
            )

        category_a = list_categories(db, household_a.id)[0]
        with pytest.raises(FoodItemValidationError):
            create_food_item(
                db,
                household_a.id,
                name="Onion",
                category_id=category_a.id,
                canonical_unit="bushel",
            )
    finally:
        db.rollback()
        db.close()


def test_list_filters_inactive_and_update_lifecycle() -> None:
    db = SessionLocal()
    try:
        household = create_household(db, f"Lifecycle Home {uuid.uuid4()}")
        dairy = next(c for c in list_categories(db, household.id) if c.name == "Dairy")
        item = create_food_item(
            db,
            household.id,
            name="Milk",
            category_id=dairy.id,
            canonical_unit="fl oz",
        )
        assert item.canonical_unit == "fl_oz"

        updated = update_food_item(
            db,
            household.id,
            item.id,
            notes="Whole milk",
            set_notes=True,
            active=False,
            canonical_unit="cup",
        )
        assert updated.notes == "Whole milk"
        assert updated.active is False
        assert updated.canonical_unit == "cup"

        assert list_food_items(db, household.id) == []
        assert get_food_item(db, household.id, item.id) is not None
        assert len(list_food_items(db, household.id, include_inactive=True)) == 1
    finally:
        db.rollback()
        db.close()


def test_name_unique_per_household_and_cross_household_isolation() -> None:
    db = SessionLocal()
    try:
        household_a = create_household(db, f"Dup A {uuid.uuid4()}")
        household_b = create_household(db, f"Dup B {uuid.uuid4()}")
        cat_a = list_categories(db, household_a.id)[0]
        cat_b = list_categories(db, household_b.id)[0]

        item = create_food_item(
            db,
            household_a.id,
            name="Rice",
            category_id=cat_a.id,
            canonical_unit="lb",
        )
        create_food_item(
            db,
            household_b.id,
            name="Rice",
            category_id=cat_b.id,
            canonical_unit="lb",
        )

        with pytest.raises(FoodItemConflictError):
            create_food_item(
                db,
                household_a.id,
                name="Rice",
                category_id=cat_a.id,
                canonical_unit="oz",
            )

        with pytest.raises(FoodItemNotFoundError):
            update_food_item(
                db,
                household_b.id,
                item.id,
                name="Hacked",
            )
    finally:
        db.rollback()
        db.close()


def test_clear_notes_via_update() -> None:
    db = SessionLocal()
    try:
        household = create_household(db, f"Notes Home {uuid.uuid4()}")
        category = create_category(db, household.id, name=f"Custom-{uuid.uuid4().hex[:6]}")
        item = create_food_item(
            db,
            household.id,
            name="Beans",
            category_id=category.id,
            canonical_unit="each",
            notes="Canned",
        )
        cleared = update_food_item(
            db,
            household.id,
            item.id,
            notes=None,
            set_notes=True,
        )
        assert cleared.notes is None
    finally:
        db.rollback()
        db.close()
