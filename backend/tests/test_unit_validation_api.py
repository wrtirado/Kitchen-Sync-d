import uuid

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


client = TestClient(app)
settings = get_settings()


def _auth_headers() -> dict[str, str]:
    login = client.post(
        "/auth/login",
        json={
            "email": settings.seed_user_1_email,
            "password": settings.seed_user_1_password,
        },
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_units_catalog_and_validation_endpoints() -> None:
    headers = _auth_headers()

    catalog = client.get("/units", headers=headers)
    assert catalog.status_code == 200
    body = catalog.json()
    assert "lb" in body["units"]
    assert "each" in body["by_family"]["count"]

    valid = client.post(
        "/units/validate-canonical",
        headers=headers,
        json={"unit": "fl_oz"},
    )
    assert valid.status_code == 200
    assert valid.json()["ok"] is True
    assert valid.json()["unit"] == "fl_oz"
    assert valid.json()["family"] == "volume"
    assert valid.json()["field"] == "canonical_unit"

    invalid = client.post(
        "/units/validate-canonical",
        headers=headers,
        json={"unit": "bushel"},
    )
    assert invalid.status_code == 200
    assert invalid.json()["ok"] is False
    assert invalid.json()["code"] == "unknown_unit"
    assert invalid.json()["reason"]

    compatibility = client.post(
        "/units/validate-compatibility",
        headers=headers,
        json={"from_unit": "each", "to_unit": "oz"},
    )
    assert compatibility.status_code == 200
    assert compatibility.json()["ok"] is False
    assert compatibility.json()["code"] == "count_family_mismatch"


def test_food_item_create_and_patch_return_field_scoped_unit_errors() -> None:
    headers = _auth_headers()
    category_id = client.get("/categories", headers=headers).json()[0]["id"]

    created = client.post(
        "/food-items",
        headers=headers,
        json={
            "name": f"UnitErr-{uuid.uuid4().hex[:6]}",
            "category_id": category_id,
            "canonical_unit": "bushel",
        },
    )
    assert created.status_code == 400
    detail = created.json()["detail"]
    assert detail["field"] == "canonical_unit"
    assert detail["code"] == "unknown_unit"
    assert "supported inventory unit" in detail["message"]

    ok = client.post(
        "/food-items",
        headers=headers,
        json={
            "name": f"UnitOk-{uuid.uuid4().hex[:6]}",
            "category_id": category_id,
            "canonical_unit": "lb",
        },
    )
    assert ok.status_code == 201
    item_id = ok.json()["id"]

    patched = client.patch(
        f"/food-items/{item_id}",
        headers=headers,
        json={"canonical_unit": "stone"},
    )
    assert patched.status_code == 400
    patch_detail = patched.json()["detail"]
    assert patch_detail["field"] == "canonical_unit"
    assert patch_detail["code"] == "unknown_unit"
