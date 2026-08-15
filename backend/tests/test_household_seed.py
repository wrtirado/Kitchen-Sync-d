import uuid

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import User
from app.services.auth import ensure_seed_users
from app.services.categories import list_categories, update_category
from app.services.household_seed import (
    create_household,
    seed_household_catalog,
)
from app.services.locations import delete_location, get_location, get_location_tree, update_location
from app.services.seed_data import (
    EXPECTED_STARTER_LOCATION_COUNT,
    STARTER_CATEGORIES,
    STARTER_CATEGORY_NAMES,
    STARTER_LOCATION_TREE,
)


client = TestClient(app)


def test_starter_definitions_match_prd() -> None:
    assert STARTER_CATEGORY_NAMES == [
        "Produce",
        "Meat & Seafood",
        "Dairy",
        "Frozen",
        "Pantry",
        "Baking",
        "Bread & Bakery",
        "Snacks",
        "Beverages",
        "Condiments",
        "Other",
    ]
    assert [item["sort_order"] for item in STARTER_CATEGORIES] == list(range(11))

    assert len(STARTER_LOCATION_TREE) == 1
    house = STARTER_LOCATION_TREE[0]
    assert house["name"] == "House"
    child_names = [child["name"] for child in house["children"]]
    assert child_names == [
        "Pantry",
        "Refrigerator",
        "Kitchen Freezer",
        "Garage",
    ]
    garage = next(child for child in house["children"] if child["name"] == "Garage")
    assert [child["name"] for child in garage["children"]] == [
        "Chest Freezer",
        "Shelves",
    ]


def test_create_household_seeds_catalog_once() -> None:
    db = SessionLocal()
    try:
        household = create_household(db, f"Seeded Home {uuid.uuid4()}")
        first = seed_household_catalog(db, household.id)
        second = seed_household_catalog(db, household.id)

        assert [c.name for c in first.categories] == STARTER_CATEGORY_NAMES
        assert [c.name for c in second.categories] == STARTER_CATEGORY_NAMES
        assert len(first.locations) == EXPECTED_STARTER_LOCATION_COUNT
        assert len(second.locations) == EXPECTED_STARTER_LOCATION_COUNT
        assert {c.id for c in first.categories} == {c.id for c in second.categories}
        assert {loc.id for loc in first.locations} == {
            loc.id for loc in second.locations
        }

        tree = get_location_tree(db, household.id)
        assert tree[0].name == "House"
        assert [child.name for child in tree[0].children] == [
            "Pantry",
            "Refrigerator",
            "Kitchen Freezer",
            "Garage",
        ]
    finally:
        db.rollback()
        db.close()


def test_seeded_records_remain_editable_via_services() -> None:
    db = SessionLocal()
    try:
        household = create_household(db, f"Editable Home {uuid.uuid4()}")
        categories = list_categories(db, household.id)
        produce = next(c for c in categories if c.name == "Produce")
        updated_category = update_category(
            db,
            household.id,
            produce.id,
            name="Fresh Produce",
            sort_order=99,
            active=False,
        )
        assert updated_category.name == "Fresh Produce"
        assert updated_category.sort_order == 99
        assert updated_category.active is False

        tree = get_location_tree(db, household.id)
        pantry = next(child for child in tree[0].children if child.name == "Pantry")
        garage = next(child for child in tree[0].children if child.name == "Garage")
        moved = update_location(
            db,
            household.id,
            pantry.id,
            parent_location_id=garage.id,
            set_parent=True,
            sort_order=2,
        )
        assert moved.parent_location_id == garage.id
        assert moved.sort_order == 2
    finally:
        db.rollback()
        db.close()


def test_ensure_seed_users_populates_default_household_catalog() -> None:
    db = SessionLocal()
    suffix = uuid.uuid4().hex[:8]
    custom = get_settings().model_copy(
        update={
            "household_name": f"Seed Catalog {suffix}",
            "seed_user_1_email": f"sc1-{suffix}@example.com",
            "seed_user_2_email": f"sc2-{suffix}@example.com",
        }
    )
    try:
        household = ensure_seed_users(db, settings=custom)
        ensure_seed_users(db, settings=custom)

        categories = list_categories(db, household.id)
        names = [c.name for c in categories]
        for expected in STARTER_CATEGORY_NAMES:
            assert expected in names

        tree = get_location_tree(db, household.id)
        assert any(node.name == "House" for node in tree)
    finally:
        db.close()


def test_ensure_seed_users_does_not_resurrect_deleted_locations() -> None:
    db = SessionLocal()
    suffix = uuid.uuid4().hex[:8]
    custom = get_settings().model_copy(
        update={
            "household_name": f"NoResurrect {suffix}",
            "seed_user_1_email": f"nr1-{suffix}@example.com",
            "seed_user_2_email": f"nr2-{suffix}@example.com",
        }
    )
    try:
        household = ensure_seed_users(db, settings=custom)
        tree = get_location_tree(db, household.id)
        house = next(node for node in tree if node.name == "House")
        garage = next(child for child in house.children if child.name == "Garage")
        chest = next(
            child for child in garage.children if child.name == "Chest Freezer"
        )
        delete_location(db, household.id, chest.id)
        ensure_seed_users(db, settings=custom)
        assert get_location(db, household.id, chest.id) is None
    finally:
        db.close()


def test_seeded_catalog_editable_via_api() -> None:
    db = SessionLocal()
    try:
        household = create_household(db, f"Editable API Home {uuid.uuid4()}")
        password = "seed-edit-password"
        email = f"seed-edit-{uuid.uuid4()}@example.com"
        db.add(
            User(
                household_id=household.id,
                email=email,
                password_hash=hash_password(password),
                active=True,
            )
        )
        db.commit()
    finally:
        db.close()

    login = client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    categories = client.get("/categories", headers=headers)
    assert categories.status_code == 200
    body = categories.json()
    assert "Dairy" in [item["name"] for item in body]

    dairy = next(item for item in body if item["name"] == "Dairy")
    patched = client.patch(
        f"/categories/{dairy['id']}",
        headers=headers,
        json={"sort_order": dairy["sort_order"]},
    )
    assert patched.status_code == 200

    locations = client.get("/locations", headers=headers)
    assert locations.status_code == 200
    house = next(node for node in locations.json() if node["name"] == "House")
    fridge = next(
        child for child in house["children"] if child["name"] == "Refrigerator"
    )
    renamed = client.patch(
        f"/locations/{fridge['id']}",
        headers=headers,
        json={"name": "Fridge"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Fridge"


def test_new_household_via_create_path_has_no_manual_sql() -> None:
    """Fresh households created through the helper get catalog data automatically."""
    db = SessionLocal()
    try:
        household = create_household(db, f"API Path Home {uuid.uuid4()}")
        password = "seed-path-password"
        email = f"seed-path-{uuid.uuid4()}@example.com"
        db.add(
            User(
                household_id=household.id,
                email=email,
                password_hash=hash_password(password),
                active=True,
            )
        )
        db.commit()
    finally:
        db.close()

    token = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    categories = client.get("/categories", headers=headers)
    assert categories.status_code == 200
    assert [item["name"] for item in categories.json()] == STARTER_CATEGORY_NAMES

    locations = client.get("/locations", headers=headers)
    assert locations.status_code == 200
    tree = locations.json()
    assert len(tree) == 1
    assert tree[0]["name"] == "House"
    assert len(tree[0]["children"]) == 4
