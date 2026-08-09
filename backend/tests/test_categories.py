from datetime import timezone
import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.db.session import SessionLocal
from app.models import FoodCategory, Household
from app.services.categories import (
    CategoryConflictError,
    CategoryNotFoundError,
    create_category,
    get_category,
    list_categories,
    update_category,
)


def test_create_food_category_with_household_scope_and_timestamps() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Category Home {uuid.uuid4()}")
        db.add(household)
        db.flush()

        category = FoodCategory(
            household_id=household.id,
            name="Produce",
            sort_order=1,
        )
        db.add(category)
        db.commit()
        db.refresh(category)

        assert category.id is not None
        assert category.household_id == household.id
        assert category.active is True
        assert category.sort_order == 1
        assert category.created_at.tzinfo is not None
        assert category.updated_at.tzinfo is not None
        assert category.created_at.utcoffset() == timezone.utc.utcoffset(None)
    finally:
        db.rollback()
        db.close()


def test_category_name_unique_per_household() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Dup Cat Home {uuid.uuid4()}")
        db.add(household)
        db.flush()

        db.add(
            FoodCategory(
                household_id=household.id,
                name="Dairy",
                sort_order=0,
            )
        )
        db.commit()

        db.add(
            FoodCategory(
                household_id=household.id,
                name="Dairy",
                sort_order=1,
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
    finally:
        db.rollback()
        db.close()


def test_same_category_name_allowed_across_households() -> None:
    db = SessionLocal()
    try:
        household_a = Household(name=f"Home A {uuid.uuid4()}")
        household_b = Household(name=f"Home B {uuid.uuid4()}")
        db.add_all([household_a, household_b])
        db.flush()

        db.add_all(
            [
                FoodCategory(
                    household_id=household_a.id,
                    name="Pantry",
                    sort_order=0,
                ),
                FoodCategory(
                    household_id=household_b.id,
                    name="Pantry",
                    sort_order=0,
                ),
            ]
        )
        db.commit()

        categories_a = list_categories(db, household_a.id, include_inactive=True)
        categories_b = list_categories(db, household_b.id, include_inactive=True)
        assert len(categories_a) == 1
        assert len(categories_b) == 1
        assert categories_a[0].name == "Pantry"
        assert categories_b[0].name == "Pantry"
    finally:
        db.rollback()
        db.close()


def test_list_categories_orders_and_filters_inactive() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Order Home {uuid.uuid4()}")
        db.add(household)
        db.flush()

        create_category(db, household.id, name="Zucchini", sort_order=2)
        create_category(db, household.id, name="Apples", sort_order=1)
        create_category(db, household.id, name="Bananas", sort_order=1)
        inactive = create_category(
            db,
            household.id,
            name="Archived",
            sort_order=0,
            active=False,
        )

        active_only = list_categories(db, household.id)
        assert [c.name for c in active_only] == ["Apples", "Bananas", "Zucchini"]
        assert all(c.active for c in active_only)

        all_categories = list_categories(
            db,
            household.id,
            include_inactive=True,
        )
        assert [c.name for c in all_categories] == [
            "Archived",
            "Apples",
            "Bananas",
            "Zucchini",
        ]
        assert get_category(db, household.id, inactive.id) is not None
    finally:
        db.rollback()
        db.close()


def test_update_category_rename_reorder_deactivate() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Update Home {uuid.uuid4()}")
        db.add(household)
        db.flush()

        category = create_category(
            db,
            household.id,
            name="Snacks",
            sort_order=5,
        )
        updated = update_category(
            db,
            household.id,
            category.id,
            name="Treats",
            sort_order=1,
            active=False,
        )
        assert updated.name == "Treats"
        assert updated.sort_order == 1
        assert updated.active is False

        assert list_categories(db, household.id) == []
        assert (
            get_category(db, household.id, category.id) is not None
        )
    finally:
        db.rollback()
        db.close()


def test_update_category_rejects_cross_household_id() -> None:
    db = SessionLocal()
    try:
        household_a = Household(name=f"A {uuid.uuid4()}")
        household_b = Household(name=f"B {uuid.uuid4()}")
        db.add_all([household_a, household_b])
        db.flush()

        category = create_category(db, household_a.id, name="Frozen")
        with pytest.raises(CategoryNotFoundError):
            update_category(
                db,
                household_b.id,
                category.id,
                name="Should Fail",
            )
    finally:
        db.rollback()
        db.close()


def test_create_category_conflict_raises_domain_error() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Conflict Home {uuid.uuid4()}")
        db.add(household)
        db.flush()

        create_category(db, household.id, name="Baking")
        with pytest.raises(CategoryConflictError):
            create_category(db, household.id, name="Baking")
    finally:
        db.rollback()
        db.close()
