from datetime import date
from decimal import Decimal
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import InventoryLot, InventoryTransaction, User
from app.services.household_seed import create_household

client = TestClient(app)
settings = get_settings()


def _login(email: str, password: str) -> str:
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create_isolated_user() -> str:
    db = SessionLocal()
    try:
        household = create_household(db, f"Recipe API Home {uuid.uuid4()}")
        password = "test-password-123"
        email = f"recipe-other-{uuid.uuid4()}@example.com"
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


def _produce_and_item(headers: dict[str, str], *, unit: str = "lb", name: str | None = None) -> str:
    categories = client.get("/categories", headers=headers)
    produce = next(item for item in categories.json() if item["name"] == "Produce")
    created = client.post(
        "/food-items",
        headers=headers,
        json={
            "name": name or f"Item-{uuid.uuid4().hex[:8]}",
            "category_id": produce["id"],
            "canonical_unit": unit,
        },
    )
    assert created.status_code == 201
    return created.json()["id"]


def _txn_and_lot_counts() -> tuple[int, int]:
    db = SessionLocal()
    try:
        txns = db.scalar(select(func.count()).select_from(InventoryTransaction)) or 0
        lots = db.scalar(select(func.count()).select_from(InventoryLot)) or 0
        return int(txns), int(lots)
    finally:
        db.close()


def test_recipes_require_authentication() -> None:
    assert client.get("/recipes").status_code == 401
    assert client.post("/recipes", json={"name": "X"}).status_code == 401


def test_recipe_crud_preview_and_no_inventory_mutation() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    onion_id = _produce_and_item(headers, unit="lb", name=f"Onion-{uuid.uuid4().hex[:8]}")
    garlic_id = _produce_and_item(headers, unit="oz", name=f"Garlic-{uuid.uuid4().hex[:8]}")

    lot = client.post(
        "/inventory/lots",
        headers=headers,
        json={
            "food_item_id": onion_id,
            "original_quantity": "2",
            "total_purchase_cost": "6",
            "canonical_unit": "lb",
            "purchase_date": date.today().isoformat(),
        },
    )
    assert lot.status_code == 201
    before_txns, before_lots = _txn_and_lot_counts()

    created = client.post(
        "/recipes",
        headers=headers,
        json={
            "name": f"Soup-{uuid.uuid4().hex[:6]}",
            "description": "Template only",
            "instructions": "Simmer",
            "ingredients": [
                {
                    "food_item_id": onion_id,
                    "quantity": "1",
                    "unit": "lb",
                    "sort_order": 0,
                    "notes": "diced",
                },
                {
                    "food_item_id": garlic_id,
                    "quantity": "2",
                    "unit": "oz",
                    "sort_order": 1,
                },
            ],
        },
    )
    assert created.status_code == 201
    body = created.json()
    recipe_id = body["id"]
    assert [row["sort_order"] for row in body["ingredients"]] == [0, 1]
    after_create_txns, after_create_lots = _txn_and_lot_counts()
    assert after_create_txns == before_txns
    assert after_create_lots == before_lots

    listed = client.get("/recipes", headers=headers)
    assert listed.status_code == 200
    listed_item = next(item for item in listed.json()["items"] if item["id"] == recipe_id)
    assert Decimal(listed_item["estimated_total_cost"]) == Decimal("3")

    detail = client.get(f"/recipes/{recipe_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["ingredients"][0]["food_item_id"] == onion_id

    bad_unit = client.post(
        "/recipes",
        headers=headers,
        json={
            "name": "Bad unit",
            "ingredients": [
                {
                    "food_item_id": onion_id,
                    "quantity": "1",
                    "unit": "cup",
                    "sort_order": 0,
                }
            ],
        },
    )
    assert bad_unit.status_code == 400

    onion_line = body["ingredients"][0]
    patched = client.patch(
        f"/recipes/{recipe_id}",
        headers=headers,
        json={
            "instructions": "Simmer longer",
            "ingredients": [
                {
                    "id": onion_line["id"],
                    "food_item_id": onion_id,
                    "quantity": "1.5",
                    "unit": "lb",
                    "sort_order": 0,
                }
            ],
        },
    )
    assert patched.status_code == 200
    assert patched.json()["instructions"] == "Simmer longer"
    assert len(patched.json()["ingredients"]) == 1
    assert Decimal(patched.json()["ingredients"][0]["quantity"]) == Decimal("1.5")

    preview = client.get(f"/recipes/{recipe_id}/preview", headers=headers)
    assert preview.status_code == 200
    preview_body = preview.json()
    assert preview_body["estimated"] is True
    onion_preview = preview_body["ingredients"][0]
    assert onion_preview["missing"] is False
    assert Decimal(onion_preview["estimated_cost"]) == Decimal("4.5")
    assert Decimal(preview_body["estimated_total_cost"]) == Decimal("4.5")

    other = _create_isolated_user()
    other_headers = _headers(other)
    assert client.get(f"/recipes/{recipe_id}", headers=other_headers).status_code == 404
    assert client.get(f"/recipes/{recipe_id}/preview", headers=other_headers).status_code == 404

    deleted = client.delete(f"/recipes/{recipe_id}", headers=headers)
    assert deleted.status_code == 200
    assert deleted.json()["active"] is False
    listed_after = client.get("/recipes", headers=headers)
    assert all(item["id"] != recipe_id for item in listed_after.json()["items"])
    listed_inactive = client.get("/recipes?include_inactive=true", headers=headers)
    assert any(item["id"] == recipe_id for item in listed_inactive.json()["items"])

    after_txns, after_lots = _txn_and_lot_counts()
    assert after_txns == before_txns
    assert after_lots == before_lots
