from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch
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
        household = create_household(db, f"Meal Plan API Home {uuid.uuid4()}")
        password = "test-password-123"
        email = f"meal-other-{uuid.uuid4()}@example.com"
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


def _recipe(headers: dict[str, str], onion_id: str, garlic_id: str) -> str:
    created = client.post(
        "/recipes",
        headers=headers,
        json={
            "name": f"Soup-{uuid.uuid4().hex[:6]}",
            "ingredients": [
                {
                    "food_item_id": onion_id,
                    "quantity": "1",
                    "unit": "lb",
                    "sort_order": 0,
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
    return created.json()["id"]


def test_meal_plan_requires_authentication() -> None:
    assert client.get("/meal-plan", params={"week": date.today().isoformat()}).status_code == 401
    assert client.post("/meal-plan/instances", json={}).status_code == 401


def test_week_requires_week_param() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    assert client.get("/meal-plan", headers=headers).status_code == 422


def test_create_week_patch_cancel_and_no_inventory_transactions() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    onion_id = _produce_and_item(headers, unit="lb")
    garlic_id = _produce_and_item(headers, unit="oz")
    lot = client.post(
        "/inventory/lots",
        headers=headers,
        json={
            "food_item_id": onion_id,
            "original_quantity": "1",
            "total_purchase_cost": "4",
            "canonical_unit": "lb",
            "purchase_date": date.today().isoformat(),
        },
    )
    assert lot.status_code == 201
    recipe_id = _recipe(headers, onion_id, garlic_id)
    before_txns, before_lots = _txn_and_lot_counts()
    week_start = date.today().isoformat()

    created = client.post(
        "/meal-plan/instances",
        headers=headers,
        json={
            "recipe_id": recipe_id,
            "planned_date": week_start,
            "meal_type": "DINNER",
        },
    )
    assert created.status_code == 201
    instance = created.json()
    assert instance["name_snapshot"].startswith("Soup-")
    assert instance["status"] == "PLANNED"
    assert Decimal(instance["ingredients"][0]["quantity_canonical"]) > 0

    week = client.get("/meal-plan", headers=headers, params={"week": week_start})
    assert week.status_code == 200
    body = week.json()
    assert body["week_start"] == week_start
    dinners = body["days"][0]["meals"]["DINNER"]
    assert any(row["id"] == instance["id"] for row in dinners)
    onion_impact = next(
        row for row in body["inventory_impact"] if row["food_item_id"] == onion_id
    )
    assert Decimal(onion_impact["allocated"]) == Decimal("1.0000")
    assert Decimal(onion_impact["available"]) == Decimal("0")
    assert Decimal(onion_impact["shortfall"]) == Decimal("0")

    inventory = client.get("/inventory", headers=headers)
    listed = next(
        row for row in inventory.json()["items"] if row["food_item_id"] == onion_id
    )
    assert listed["allocated"] == onion_impact["allocated"]
    assert listed["available"] == onion_impact["available"]
    assert listed["shortfall"] == onion_impact["shortfall"]

    detail = client.get(f"/meal-plan/instances/{instance['id']}", headers=headers)
    assert detail.status_code == 200

    onion_ing = next(
        row for row in instance["ingredients"] if row["food_item_id"] == onion_id
    )
    patched = client.patch(
        f"/meal-plan/instances/{instance['id']}",
        headers=headers,
        json={
            "meal_type": "LUNCH",
            "planned_date": (date.today() + timedelta(days=1)).isoformat(),
            "ingredients": [
                {
                    "id": onion_ing["id"],
                    "food_item_id": onion_id,
                    "quantity": "2",
                    "unit": "lb",
                    "sort_order": 0,
                }
            ],
        },
    )
    assert patched.status_code == 200
    assert patched.json()["meal_type"] == "LUNCH"
    onion_after = next(
        row
        for row in patched.json()["ingredients"]
        if row["food_item_id"] == onion_id
    )
    assert Decimal(onion_after["quantity_canonical"]) == Decimal("2.0000")

    refreshed = client.get("/meal-plan", headers=headers, params={"week": week_start})
    lunches = refreshed.json()["days"][1]["meals"]["LUNCH"]
    assert any(row["id"] == instance["id"] for row in lunches)
    impact = next(
        row
        for row in refreshed.json()["inventory_impact"]
        if row["food_item_id"] == onion_id
    )
    assert Decimal(impact["allocated"]) == Decimal("2.0000")
    assert Decimal(impact["shortfall"]) == Decimal("1.0000")
    assert Decimal(impact["available"]) == Decimal("0")

    cancelled = client.delete(
        f"/meal-plan/instances/{instance['id']}",
        headers=headers,
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["mode"] == "cancelled"
    assert cancelled.json()["instance"]["status"] == "CANCELLED"
    week_after = client.get("/meal-plan", headers=headers, params={"week": week_start})
    assert all(
        row["id"] != instance["id"]
        for day in week_after.json()["days"]
        for meals in day["meals"].values()
        for row in meals
    )
    after_txns, after_lots = _txn_and_lot_counts()
    assert after_txns == before_txns
    assert after_lots == before_lots

    again = client.delete(
        f"/meal-plan/instances/{instance['id']}",
        headers=headers,
    )
    assert again.status_code == 200


def test_forbidden_cross_household_and_hard_delete_rules() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    other = _headers(_create_isolated_user())
    onion_id = _produce_and_item(headers)
    garlic_id = _produce_and_item(headers, unit="oz")
    recipe_id = _recipe(headers, onion_id, garlic_id)
    created = client.post(
        "/meal-plan/instances",
        headers=headers,
        json={
            "recipe_id": recipe_id,
            "planned_date": date.today().isoformat(),
            "meal_type": "BREAKFAST",
        },
    )
    instance_id = created.json()["id"]
    assert (
        client.get(f"/meal-plan/instances/{instance_id}", headers=other).status_code
        == 404
    )
    hard = client.delete(
        f"/meal-plan/instances/{instance_id}",
        headers=headers,
        params={"hard": "true"},
    )
    assert hard.status_code == 200
    assert hard.json()["deleted"] is True
    assert (
        client.get(f"/meal-plan/instances/{instance_id}", headers=headers).status_code
        == 404
    )

    created2 = client.post(
        "/meal-plan/instances",
        headers=headers,
        json={
            "recipe_id": recipe_id,
            "planned_date": date.today().isoformat(),
            "meal_type": "SNACK",
        },
    )
    other_id = created2.json()["id"]
    client.delete(f"/meal-plan/instances/{other_id}", headers=headers)
    blocked = client.delete(
        f"/meal-plan/instances/{other_id}",
        headers=headers,
        params={"hard": "true"},
    )
    assert blocked.status_code == 400


def test_hook_invoked_on_create_edit_cancel() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    onion_id = _produce_and_item(headers)
    garlic_id = _produce_and_item(headers, unit="oz")
    recipe_id = _recipe(headers, onion_id, garlic_id)
    calls: list[str] = []

    def _capture(summary, context, **_kwargs):
        calls.append(context.operation)

    with patch(
        "app.services.meal_plan.on_allocation_changed",
        side_effect=_capture,
    ):
        created = client.post(
            "/meal-plan/instances",
            headers=headers,
            json={
                "recipe_id": recipe_id,
                "planned_date": date.today().isoformat(),
                "meal_type": "DINNER",
            },
        )
        instance_id = created.json()["id"]
        client.patch(
            f"/meal-plan/instances/{instance_id}",
            headers=headers,
            json={"meal_type": "LUNCH"},
        )
        client.delete(f"/meal-plan/instances/{instance_id}", headers=headers)
    assert calls == ["create", "edit", "cancel"]
