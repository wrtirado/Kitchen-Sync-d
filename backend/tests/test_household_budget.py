from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from tests.shopping_helpers import isolated_headers


client = TestClient(app)


def test_budget_requires_authentication() -> None:
    assert client.get("/household/budget").status_code == 401
    assert client.patch("/household/budget", json={"weekly_food_budget": "10"}).status_code == 401


def test_get_and_patch_weekly_food_budget_household_scoped() -> None:
    headers_a = isolated_headers()
    headers_b = isolated_headers()

    initial = client.get("/household/budget", headers=headers_a)
    assert initial.status_code == 200
    assert initial.json()["weekly_food_budget"] is None

    patched = client.patch(
        "/household/budget",
        headers=headers_a,
        json={"weekly_food_budget": "150.50"},
    )
    assert patched.status_code == 200
    assert Decimal(patched.json()["weekly_food_budget"]) == Decimal("150.50")

    me = client.get("/auth/me", headers=headers_a)
    assert Decimal(me.json()["household"]["weekly_food_budget"]) == Decimal("150.50")

    other = client.get("/household/budget", headers=headers_b)
    assert other.json()["weekly_food_budget"] is None

    cleared = client.patch(
        "/household/budget",
        headers=headers_a,
        json={"weekly_food_budget": None},
    )
    assert cleared.status_code == 200
    assert cleared.json()["weekly_food_budget"] is None


def test_budget_rejects_negative() -> None:
    headers = isolated_headers()
    response = client.patch(
        "/household/budget",
        headers=headers,
        json={"weekly_food_budget": "-1"},
    )
    assert response.status_code == 422
