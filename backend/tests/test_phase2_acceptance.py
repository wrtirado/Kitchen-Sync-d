"""Phase 2 acceptance: fresh household → seeded catalog → editable → food items.

PRD acceptance criteria:
1. Configure categories and nested storage locations
2. Create food items with canonical units and categories
3. Incompatible unit conversions are rejected
4. Seeds load for a fresh household without manual SQL
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import User
from app.services.categories import list_categories, update_category
from app.services.food_items import (
    FoodItemValidationError,
    create_food_item,
    list_food_items,
)
from app.services.household_seed import create_household
from app.services.locations import get_location_tree, update_location
from app.services.seed_data import (
    EXPECTED_STARTER_LOCATION_COUNT,
    STARTER_CATEGORY_NAMES,
)
from app.services.units import validate_unit_compatibility


client = TestClient(app)


def _login_headers(email: str, password: str) -> dict[str, str]:
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _fresh_household_session() -> tuple[dict[str, str], uuid.UUID]:
    db = SessionLocal()
    try:
        household = create_household(db, f"Phase2 Accept {uuid.uuid4()}")
        email = f"phase2-{uuid.uuid4()}@example.com"
        password = "phase2-accept-pass"
        db.add(
            User(
                household_id=household.id,
                email=email,
                password_hash=hash_password(password),
                active=True,
            )
        )
        db.commit()
        household_id = household.id
    finally:
        db.close()
    return _login_headers(email, password), household_id


def _count_location_nodes(nodes) -> int:
    total = 0
    for node in nodes:
        total += 1 + _count_location_nodes(node.children)
    return total


def test_phase2_acceptance_fresh_household_catalog_flow() -> None:
    headers, household_id = _fresh_household_session()

    # 4) Seeds present without manual SQL — visible via catalog APIs on first login
    categories = client.get("/categories", headers=headers)
    assert categories.status_code == 200
    category_names = [item["name"] for item in categories.json()]
    assert category_names == STARTER_CATEGORY_NAMES

    locations = client.get(
        "/locations",
        headers=headers,
        params={"include_inactive": True},
    )
    assert locations.status_code == 200
    tree = locations.json()
    assert len(tree) == 1
    assert tree[0]["name"] == "House"
    assert len(tree[0]["children"]) == 4

    # 1) Categories + nested locations are immediately editable
    dairy = next(item for item in categories.json() if item["name"] == "Dairy")
    renamed = client.patch(
        f"/categories/{dairy['id']}",
        headers=headers,
        json={"name": "Dairy & Eggs"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Dairy & Eggs"

    garage = next(
        child for child in tree[0]["children"] if child["name"] == "Garage"
    )
    child = client.post(
        "/locations",
        headers=headers,
        json={
            "name": "Wall Shelves",
            "parent_location_id": garage["id"],
        },
    )
    assert child.status_code == 201
    assert child.json()["parent_location_id"] == garage["id"]

    # 2) Food items with canonical unit + category
    produce = next(
        item
        for item in client.get("/categories", headers=headers).json()
        if item["name"] == "Produce"
    )
    created = client.post(
        "/food-items",
        headers=headers,
        json={
            "name": "Yellow Onion",
            "category_id": produce["id"],
            "canonical_unit": "each",
            "notes": "Catalog-only; no inventory lot required",
        },
    )
    assert created.status_code == 201
    assert created.json()["canonical_unit"] == "each"
    assert created.json()["category_id"] == produce["id"]

    listed = client.get("/food-items", headers=headers)
    assert listed.status_code == 200
    assert "Yellow Onion" in [item["name"] for item in listed.json()]

    # 3) Incompatible units / conversions rejected with clear feedback
    bad_unit = client.post(
        "/food-items",
        headers=headers,
        json={
            "name": "Bad Unit Item",
            "category_id": produce["id"],
            "canonical_unit": "bushel",
        },
    )
    assert bad_unit.status_code == 400
    detail = bad_unit.json()["detail"]
    assert detail["field"] == "canonical_unit"

    validation = client.post(
        "/units/validate-compatibility",
        headers=headers,
        json={"from_unit": "each", "to_unit": "oz"},
    )
    assert validation.status_code == 200
    assert validation.json()["ok"] is False
    assert validation.json()["code"] == "count_family_mismatch"

    density = validate_unit_compatibility("cup", "oz")
    assert density.ok is False
    assert density.code == "incompatible_family"

    # Catalog usability does not require inventory / purchase-lot workflows
    db = SessionLocal()
    try:
        assert len(list_categories(db, household_id)) >= 11
        house_tree = get_location_tree(db, household_id, include_inactive=True)
        assert len(house_tree[0].children) >= 4
        assert len(list_food_items(db, household_id)) == 1

        produce_row = next(
            c for c in list_categories(db, household_id) if c.name == "Produce"
        )
        update_category(db, household_id, produce_row.id, sort_order=0)
        house = get_location_tree(db, household_id)[0]
        update_location(db, household_id, house.id, name="Main House")

        with pytest.raises(FoodItemValidationError) as exc_info:
            create_food_item(
                db,
                household_id,
                name="Should Fail",
                category_id=produce_row.id,
                canonical_unit="not-a-unit",
            )
        assert exc_info.value.field == "canonical_unit"
    finally:
        db.close()


def test_phase2_acceptance_seed_counts_match_prd() -> None:
    db = SessionLocal()
    try:
        household = create_household(db, f"Seed Count {uuid.uuid4()}")
        categories = list_categories(db, household.id, include_inactive=True)
        locations = get_location_tree(db, household.id, include_inactive=True)
        assert [c.name for c in categories] == STARTER_CATEGORY_NAMES
        assert _count_location_nodes(locations) == EXPECTED_STARTER_LOCATION_COUNT
        assert list_food_items(db, household.id) == []
    finally:
        db.rollback()
        db.close()
