from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


client = TestClient(app)
settings = get_settings()


def test_login_me_logout_flow() -> None:
    login_response = client.post(
        "/auth/login",
        json={
            "email": settings.seed_user_1_email,
            "password": settings.seed_user_1_password,
        },
    )
    assert login_response.status_code == 200
    body = login_response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == settings.seed_user_1_email.lower()
    assert body["household_id"]
    assert "password_hash" not in body["user"]

    token = body["access_token"]
    me_response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_response.status_code == 200
    me_body = me_response.json()
    assert me_body["user"]["email"] == settings.seed_user_1_email.lower()
    assert me_body["household_id"] == body["household_id"]
    assert me_body["household"]["id"] == body["household_id"]

    logout_response = client.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert logout_response.status_code == 200
    assert logout_response.json()["detail"] == "Logged out"

    # Idempotent logout without auth
    logout_again = client.post("/auth/logout")
    assert logout_again.status_code == 200


def test_login_rejects_invalid_credentials() -> None:
    response = client.post(
        "/auth/login",
        json={
            "email": settings.seed_user_1_email,
            "password": "definitely-wrong",
        },
    )
    assert response.status_code == 401


def test_me_requires_authentication() -> None:
    response = client.get("/auth/me")
    assert response.status_code == 401

    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer not.a.valid.token"},
    )
    assert response.status_code == 401
