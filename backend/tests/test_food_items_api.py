import uuid

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import User
from app.services.household_seed import create_household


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
        household = create_household(db, f"Food API Home {uuid.uuid4()}")
        password = "test-password-123"
        email = f"food-other-{uuid.uuid4()}@example.com"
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


def test_food_items_require_authentication() -> None:
    assert client.get("/food-items").status_code == 401
    assert (
        client.post(
            "/food-items",
            json={
                "name": "Milk",
                "category_id": str(uuid.uuid4()),
                "canonical_unit": "fl_oz",
            },
        ).status_code
        == 401
    )


def test_create_list_get_patch_food_items() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _auth_headers(token)
    suffix = uuid.uuid4().hex[:8]

    categories = client.get("/categories", headers=headers)
    assert categories.status_code == 200
    produce = next(item for item in categories.json() if item["name"] == "Produce")

    created = client.post(
        "/food-items",
        headers=headers,
        json={
            "name": f"Onion-{suffix}",
            "category_id": produce["id"],
            "canonical_unit": "each",
            "notes": "Yellow",
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["name"] == f"Onion-{suffix}"
    assert body["canonical_unit"] == "each"
    assert body["notes"] == "Yellow"
    assert body["active"] is True
    item_id = body["id"]

    listed = client.get("/food-items", headers=headers)
    assert listed.status_code == 200
    assert f"Onion-{suffix}" in [item["name"] for item in listed.json()]

    detail = client.get(f"/food-items/{item_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["id"] == item_id

    patched = client.patch(
        f"/food-items/{item_id}",
        headers=headers,
        json={"notes": None, "active": False, "canonical_unit": "lb"},
    )
    assert patched.status_code == 200
    assert patched.json()["notes"] is None
    assert patched.json()["active"] is False
    assert patched.json()["canonical_unit"] == "lb"

    active_only = client.get("/food-items", headers=headers)
    assert f"Onion-{suffix}" not in [
        item["name"] for item in active_only.json()
    ]
    with_inactive = client.get(
        "/food-items",
        headers=headers,
        params={"include_inactive": True},
    )
    assert f"Onion-{suffix}" in [
        item["name"] for item in with_inactive.json()
    ]


def test_rejects_invalid_unit_and_cross_household_category() -> None:
    token_a = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    token_b = _create_isolated_user()
    headers_a = _auth_headers(token_a)
    headers_b = _auth_headers(token_b)

    cats_b = client.get("/categories", headers=headers_b).json()
    foreign_category_id = cats_b[0]["id"]

    bad_unit = client.post(
        "/food-items",
        headers=headers_a,
        json={
            "name": f"BadUnit-{uuid.uuid4().hex[:6]}",
            "category_id": client.get("/categories", headers=headers_a).json()[0][
                "id"
            ],
            "canonical_unit": "bushel",
        },
    )
    assert bad_unit.status_code == 400
    assert bad_unit.json()["detail"]["field"] == "canonical_unit"

    cross = client.post(
        "/food-items",
        headers=headers_a,
        json={
            "name": f"Cross-{uuid.uuid4().hex[:6]}",
            "category_id": foreign_category_id,
            "canonical_unit": "lb",
        },
    )
    assert cross.status_code == 400
    assert cross.json()["detail"]["field"] == "category_id"


def test_food_items_are_isolated_by_household() -> None:
    token_a = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    token_b = _create_isolated_user()
    headers_a = _auth_headers(token_a)
    category_id = client.get("/categories", headers=headers_a).json()[0]["id"]
    suffix = uuid.uuid4().hex[:8]

    created = client.post(
        "/food-items",
        headers=headers_a,
        json={
            "name": f"Secret-{suffix}",
            "category_id": category_id,
            "canonical_unit": "oz",
        },
    )
    assert created.status_code == 201
    item_id = created.json()["id"]

    other_list = client.get("/food-items", headers=_auth_headers(token_b))
    assert f"Secret-{suffix}" not in [
        item["name"] for item in other_list.json()
    ]
    assert (
        client.get(f"/food-items/{item_id}", headers=_auth_headers(token_b)).status_code
        == 404
    )
    assert (
        client.patch(
            f"/food-items/{item_id}",
            headers=_auth_headers(token_b),
            json={"name": "Hacked"},
        ).status_code
        == 404
    )
