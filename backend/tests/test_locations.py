import uuid

import pytest

from app.db.session import SessionLocal
from app.models import Household, StorageLocation
from app.services.locations import (
    LocationInUseError,
    LocationNotFoundError,
    LocationValidationError,
    create_location,
    delete_location,
    get_location,
    get_location_tree,
    list_locations,
    seed_starter_locations,
    update_location,
)
from tests.inventory_helpers import add_lot, make_household_item


def test_create_storage_location_with_optional_parent() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Loc Home {uuid.uuid4()}")
        db.add(household)
        db.flush()

        root = create_location(db, household.id, name="House", sort_order=0)
        child = create_location(
            db,
            household.id,
            name="Pantry",
            parent_location_id=root.id,
            sort_order=0,
        )

        assert root.parent_location_id is None
        assert child.parent_location_id == root.id
        assert child.household_id == household.id
        assert child.created_at is not None
        assert child.updated_at is not None
    finally:
        db.rollback()
        db.close()


def test_location_tree_orders_siblings() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Tree Home {uuid.uuid4()}")
        db.add(household)
        db.flush()

        house = create_location(db, household.id, name="House", sort_order=0)
        create_location(
            db,
            household.id,
            name="Freezer",
            parent_location_id=house.id,
            sort_order=2,
        )
        create_location(
            db,
            household.id,
            name="Pantry",
            parent_location_id=house.id,
            sort_order=1,
        )
        create_location(db, household.id, name="Shed", sort_order=1)

        tree = get_location_tree(db, household.id)
        assert [node.name for node in tree] == ["House", "Shed"]
        assert [child.name for child in tree[0].children] == ["Pantry", "Freezer"]
    finally:
        db.rollback()
        db.close()


def test_rejects_cross_household_parent() -> None:
    db = SessionLocal()
    try:
        household_a = Household(name=f"A {uuid.uuid4()}")
        household_b = Household(name=f"B {uuid.uuid4()}")
        db.add_all([household_a, household_b])
        db.flush()

        parent = create_location(db, household_a.id, name="House")
        with pytest.raises(LocationValidationError):
            create_location(
                db,
                household_b.id,
                name="Pantry",
                parent_location_id=parent.id,
            )
    finally:
        db.rollback()
        db.close()


def test_rejects_self_parent_and_descendant_cycles() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Cycle Home {uuid.uuid4()}")
        db.add(household)
        db.flush()

        house = create_location(db, household.id, name="House")
        garage = create_location(
            db,
            household.id,
            name="Garage",
            parent_location_id=house.id,
        )
        freezer = create_location(
            db,
            household.id,
            name="Chest Freezer",
            parent_location_id=garage.id,
        )

        with pytest.raises(LocationValidationError):
            update_location(
                db,
                household.id,
                house.id,
                parent_location_id=house.id,
                set_parent=True,
            )

        with pytest.raises(LocationValidationError):
            update_location(
                db,
                household.id,
                house.id,
                parent_location_id=freezer.id,
                set_parent=True,
            )
    finally:
        db.rollback()
        db.close()


def test_update_location_move_reorder_deactivate() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Move Home {uuid.uuid4()}")
        db.add(household)
        db.flush()

        house = create_location(db, household.id, name="House")
        garage = create_location(
            db,
            household.id,
            name="Garage",
            parent_location_id=house.id,
        )
        shelves = create_location(
            db,
            household.id,
            name="Shelves",
            parent_location_id=house.id,
            sort_order=5,
        )

        updated = update_location(
            db,
            household.id,
            shelves.id,
            parent_location_id=garage.id,
            set_parent=True,
            sort_order=0,
            active=False,
        )
        assert updated.parent_location_id == garage.id
        assert updated.sort_order == 0
        assert updated.active is False
        assert list_locations(db, household.id) == [
            loc
            for loc in list_locations(db, household.id, include_inactive=True)
            if loc.active
        ]
        assert get_location_tree(db, household.id, include_inactive=True)
    finally:
        db.rollback()
        db.close()


def test_update_rejects_cross_household_id() -> None:
    db = SessionLocal()
    try:
        household_a = Household(name=f"A {uuid.uuid4()}")
        household_b = Household(name=f"B {uuid.uuid4()}")
        db.add_all([household_a, household_b])
        db.flush()

        location = create_location(db, household_a.id, name="Pantry")
        with pytest.raises(LocationNotFoundError):
            update_location(
                db,
                household_b.id,
                location.id,
                name="Hacked",
            )
    finally:
        db.rollback()
        db.close()


def test_seed_starter_locations_is_idempotent_and_editable() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Seed Loc Home {uuid.uuid4()}")
        db.add(household)
        db.flush()

        first = seed_starter_locations(db, household.id)
        second = seed_starter_locations(db, household.id)
        assert len(first) == len(second)
        assert len(first) == 7  # House + 4 children + 2 garage children

        tree = get_location_tree(db, household.id)
        assert len(tree) == 1
        assert tree[0].name == "House"
        child_names = [child.name for child in tree[0].children]
        assert child_names == [
            "Pantry",
            "Refrigerator",
            "Kitchen Freezer",
            "Garage",
        ]
        garage = next(child for child in tree[0].children if child.name == "Garage")
        assert [child.name for child in garage.children] == [
            "Chest Freezer",
            "Shelves",
        ]

        house_id = tree[0].id
        updated = update_location(
            db,
            household.id,
            house_id,
            name="Main House",
        )
        assert updated.name == "Main House"

        # Top-level un-nested location remains supported
        create_location(db, household.id, name="Shed")
        tree_after = get_location_tree(db, household.id)
        assert [node.name for node in tree_after] == ["Main House", "Shed"]
    finally:
        db.rollback()
        db.close()


def test_storage_location_model_persists_null_parent() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Flat Home {uuid.uuid4()}")
        db.add(household)
        db.flush()
        location = StorageLocation(
            household_id=household.id,
            name="Basement",
            parent_location_id=None,
            sort_order=0,
        )
        db.add(location)
        db.commit()
        db.refresh(location)
        assert location.parent_location_id is None
        assert location.active is True
    finally:
        db.rollback()
        db.close()


def test_delete_location_when_unused() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Delete Home {uuid.uuid4()}")
        db.add(household)
        db.flush()
        extra = create_location(db, household.id, name="Shed")
        delete_location(db, household.id, extra.id)
        assert get_location(db, household.id, extra.id) is None
    finally:
        db.rollback()
        db.close()


def test_delete_location_rejects_children() -> None:
    db = SessionLocal()
    try:
        household = Household(name=f"Child Home {uuid.uuid4()}")
        db.add(household)
        db.flush()
        house = create_location(db, household.id, name="House")
        create_location(db, household.id, name="Pantry", parent_location_id=house.id)
        with pytest.raises(LocationInUseError):
            delete_location(db, household.id, house.id)
        assert get_location(db, household.id, house.id) is not None
    finally:
        db.rollback()
        db.close()


def test_delete_location_rejects_inventory_lots() -> None:
    db, household, item, locations, _user = make_household_item()
    try:
        target = next(loc for loc in locations if loc.name == "Pantry")
        add_lot(
            db,
            household.id,
            item.id,
            qty="1",
            unit_cost="1.00",
            location_id=target.id,
        )
        with pytest.raises(LocationInUseError):
            delete_location(db, household.id, target.id)
        assert get_location(db, household.id, target.id) is not None
    finally:
        db.rollback()
        db.close()
