import uuid

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import Household, User


client = TestClient(app)
settings = get_settings()


def _login(email: str, password: str) -> str:
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create_isolated_user() -> str:
    db = SessionLocal()
    try:
        household = Household(name=f"Other Loc Home {uuid.uuid4()}")
        db.add(household)
        db.flush()
        password = "test-password-123"
        email = f"loc-other-{uuid.uuid4()}@example.com"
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
    return _login(email, password)


def test_locations_require_authentication() -> None:
    assert client.get("/locations").status_code == 401
    assert client.post("/locations", json={"name": "House"}).status_code == 401
    assert (
        client.delete(f"/locations/{uuid.uuid4()}").status_code == 401
    )


def test_create_tree_move_and_deactivate_locations() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _auth_headers(token)
    suffix = uuid.uuid4().hex[:8]

    house = client.post(
        "/locations",
        headers=headers,
        json={"name": f"House-{suffix}", "sort_order": 0},
    )
    assert house.status_code == 201
    house_id = house.json()["id"]
    assert house.json()["parent_location_id"] is None

    pantry = client.post(
        "/locations",
        headers=headers,
        json={
            "name": f"Pantry-{suffix}",
            "parent_location_id": house_id,
            "sort_order": 1,
        },
    )
    assert pantry.status_code == 201
    pantry_id = pantry.json()["id"]

    freezer = client.post(
        "/locations",
        headers=headers,
        json={
            "name": f"Freezer-{suffix}",
            "parent_location_id": house_id,
            "sort_order": 0,
        },
    )
    assert freezer.status_code == 201
    freezer_id = freezer.json()["id"]

    tree = client.get("/locations", headers=headers)
    assert tree.status_code == 200
    house_node = next(
        node for node in tree.json() if node["name"] == f"House-{suffix}"
    )
    assert [child["name"] for child in house_node["children"]] == [
        f"Freezer-{suffix}",
        f"Pantry-{suffix}",
    ]

    moved = client.patch(
        f"/locations/{pantry_id}",
        headers=headers,
        json={"parent_location_id": freezer_id, "sort_order": 0},
    )
    assert moved.status_code == 200
    assert moved.json()["parent_location_id"] == freezer_id

    deactivated = client.patch(
        f"/locations/{pantry_id}",
        headers=headers,
        json={"active": False},
    )
    assert deactivated.status_code == 200
    assert deactivated.json()["active"] is False

    active_tree = client.get("/locations", headers=headers)
    house_active = next(
        node for node in active_tree.json() if node["name"] == f"House-{suffix}"
    )
    freezer_active = next(
        child
        for child in house_active["children"]
        if child["name"] == f"Freezer-{suffix}"
    )
    assert freezer_active["children"] == []

    with_inactive = client.get(
        "/locations",
        headers=headers,
        params={"include_inactive": True},
    )
    house_all = next(
        node for node in with_inactive.json() if node["name"] == f"House-{suffix}"
    )
    freezer_all = next(
        child
        for child in house_all["children"]
        if child["name"] == f"Freezer-{suffix}"
    )
    assert any(child["name"] == f"Pantry-{suffix}" for child in freezer_all["children"])


def test_rejects_invalid_parent_and_cycles_via_api() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _auth_headers(token)
    suffix = uuid.uuid4().hex[:8]

    house = client.post(
        "/locations",
        headers=headers,
        json={"name": f"Root-{suffix}"},
    )
    house_id = house.json()["id"]
    child = client.post(
        "/locations",
        headers=headers,
        json={
            "name": f"Child-{suffix}",
            "parent_location_id": house_id,
        },
    )
    child_id = child.json()["id"]

    missing_parent = client.post(
        "/locations",
        headers=headers,
        json={
            "name": f"Orphan-{suffix}",
            "parent_location_id": str(uuid.uuid4()),
        },
    )
    assert missing_parent.status_code == 400

    cycle = client.patch(
        f"/locations/{house_id}",
        headers=headers,
        json={"parent_location_id": child_id},
    )
    assert cycle.status_code == 400


def test_locations_are_isolated_by_household() -> None:
    token_a = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    token_b = _create_isolated_user()
    suffix = uuid.uuid4().hex[:8]

    created = client.post(
        "/locations",
        headers=_auth_headers(token_a),
        json={"name": f"Secret-{suffix}"},
    )
    assert created.status_code == 201
    location_id = created.json()["id"]

    other_tree = client.get("/locations", headers=_auth_headers(token_b))
    assert other_tree.status_code == 200
    assert f"Secret-{suffix}" not in [
        node["name"] for node in other_tree.json()
    ]

    other_patch = client.patch(
        f"/locations/{location_id}",
        headers=_auth_headers(token_b),
        json={"name": "Hacked"},
    )
    assert other_patch.status_code == 404

    other_delete = client.delete(
        f"/locations/{location_id}",
        headers=_auth_headers(token_b),
    )
    assert other_delete.status_code == 404


def test_delete_location_via_api() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _auth_headers(token)
    suffix = uuid.uuid4().hex[:8]

    parent = client.post(
        "/locations",
        headers=headers,
        json={"name": f"Parent-{suffix}"},
    )
    parent_id = parent.json()["id"]
    child = client.post(
        "/locations",
        headers=headers,
        json={
            "name": f"Child-{suffix}",
            "parent_location_id": parent_id,
        },
    )
    child_id = child.json()["id"]

    blocked = client.delete(f"/locations/{parent_id}", headers=headers)
    assert blocked.status_code == 409

    removed_child = client.delete(f"/locations/{child_id}", headers=headers)
    assert removed_child.status_code == 204

    removed_parent = client.delete(f"/locations/{parent_id}", headers=headers)
    assert removed_parent.status_code == 204

    missing = client.get(f"/locations/{parent_id}", headers=headers)
    assert missing.status_code == 404
