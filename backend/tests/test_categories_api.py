import uuid

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.main import app
from app.models import Household, User
from app.core.security import hash_password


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


def _create_isolated_user(email: str | None = None) -> tuple[str, uuid.UUID]:
    """Create a second household + user and return (token, household_id)."""
    db = SessionLocal()
    try:
        household = Household(name=f"Other Home {uuid.uuid4()}")
        db.add(household)
        db.flush()
        password = "test-password-123"
        user_email = email or f"other-{uuid.uuid4()}@example.com"
        user = User(
            household_id=household.id,
            email=user_email,
            password_hash=hash_password(password),
            active=True,
        )
        db.add(user)
        db.commit()
        household_id = household.id
    finally:
        db.close()

    token = _login(user_email, password)
    return token, household_id


def test_categories_require_authentication() -> None:
    assert client.get("/categories").status_code == 401
    assert (
        client.post("/categories", json={"name": "Produce"}).status_code == 401
    )


def test_create_list_and_patch_categories_for_seed_household() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _auth_headers(token)
    suffix = uuid.uuid4().hex[:8]

    create_a = client.post(
        "/categories",
        headers=headers,
        json={"name": f"Produce-{suffix}", "sort_order": 2},
    )
    assert create_a.status_code == 201
    body_a = create_a.json()
    assert body_a["name"] == f"Produce-{suffix}"
    assert body_a["sort_order"] == 2
    assert body_a["active"] is True
    assert body_a["household_id"]

    create_b = client.post(
        "/categories",
        headers=headers,
        json={"name": f"Apples-{suffix}", "sort_order": 1},
    )
    assert create_b.status_code == 201

    listed = client.get("/categories", headers=headers)
    assert listed.status_code == 200
    names = [item["name"] for item in listed.json()]
    # Only assert relative order among the ones we just created
    assert names.index(f"Apples-{suffix}") < names.index(f"Produce-{suffix}")

    category_id = body_a["id"]
    patched = client.patch(
        f"/categories/{category_id}",
        headers=headers,
        json={"name": f"Greens-{suffix}", "sort_order": 0, "active": False},
    )
    assert patched.status_code == 200
    patched_body = patched.json()
    assert patched_body["name"] == f"Greens-{suffix}"
    assert patched_body["sort_order"] == 0
    assert patched_body["active"] is False

    active_list = client.get("/categories", headers=headers)
    assert f"Greens-{suffix}" not in [
        item["name"] for item in active_list.json()
    ]

    with_inactive = client.get(
        "/categories",
        headers=headers,
        params={"include_inactive": True},
    )
    assert f"Greens-{suffix}" in [
        item["name"] for item in with_inactive.json()
    ]

    detail = client.get(f"/categories/{category_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["active"] is False


def test_categories_are_isolated_by_household() -> None:
    token_a = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    token_b, _household_b = _create_isolated_user()
    suffix = uuid.uuid4().hex[:8]

    created = client.post(
        "/categories",
        headers=_auth_headers(token_a),
        json={"name": f"Secret-{suffix}"},
    )
    assert created.status_code == 201
    category_id = created.json()["id"]

    other_list = client.get("/categories", headers=_auth_headers(token_b))
    assert other_list.status_code == 200
    assert f"Secret-{suffix}" not in [
        item["name"] for item in other_list.json()
    ]

    other_patch = client.patch(
        f"/categories/{category_id}",
        headers=_auth_headers(token_b),
        json={"name": "Hacked"},
    )
    assert other_patch.status_code == 404

    other_get = client.get(
        f"/categories/{category_id}",
        headers=_auth_headers(token_b),
    )
    assert other_get.status_code == 404


def test_duplicate_category_name_returns_conflict() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _auth_headers(token)
    name = f"Dup-{uuid.uuid4().hex[:8]}"

    first = client.post("/categories", headers=headers, json={"name": name})
    assert first.status_code == 201

    second = client.post("/categories", headers=headers, json={"name": name})
    assert second.status_code == 409
