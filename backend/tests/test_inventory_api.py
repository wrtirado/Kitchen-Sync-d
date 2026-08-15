from datetime import date, timedelta
from decimal import Decimal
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
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create_isolated_user() -> str:
    db = SessionLocal()
    try:
        household = create_household(db, f"Inv API Home {uuid.uuid4()}")
        password = "test-password-123"
        email = f"inv-other-{uuid.uuid4()}@example.com"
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


def _produce_and_item(headers: dict[str, str]) -> tuple[str, str]:
    categories = client.get("/categories", headers=headers)
    produce = next(item for item in categories.json() if item["name"] == "Produce")
    created = client.post(
        "/food-items",
        headers=headers,
        json={
            "name": f"Onion-{uuid.uuid4().hex[:8]}",
            "category_id": produce["id"],
            "canonical_unit": "lb",
        },
    )
    assert created.status_code == 201
    return produce["id"], created.json()["id"]


def test_inventory_requires_authentication() -> None:
    assert client.get("/inventory").status_code == 401
    assert client.post("/inventory/lots", json={}).status_code == 401


def test_create_lot_list_detail_transactions_and_value() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    _category_id, item_id = _produce_and_item(headers)
    locations = client.get("/locations", headers=headers).json()
    location_id = locations[0]["id"]

    created = client.post(
        "/inventory/lots",
        headers=headers,
        json={
            "food_item_id": item_id,
            "original_quantity": "4",
            "total_purchase_cost": "10",
            "canonical_unit": "lb",
            "purchase_date": "2026-08-01",
            "expiration_date": "2026-08-20",
            "storage_location_id": location_id,
            "store": "Costco",
            "notes": "bulk",
        },
    )
    assert created.status_code == 201
    lot = created.json()
    assert lot["grocery_trip_id"] is None
    assert Decimal(lot["unit_cost"]) == Decimal("2.5")
    assert Decimal(lot["remaining_quantity"]) == Decimal("4")
    assert lot["expiration_status"] in {"ok", "expiring_soon", "expired"}

    listed = client.get("/inventory", headers=headers)
    assert listed.status_code == 200
    rows = listed.json()["items"]
    match = next(row for row in rows if row["food_item_id"] == item_id)
    assert match["actual"] == "4.0000" or Decimal(match["actual"]) == Decimal("4")
    assert Decimal(match["value"]) == Decimal("10")
    assert Decimal(listed.json()["total_value"]) == sum(
        (Decimal(row["value"]) for row in rows),
        Decimal("0"),
    )
    assert match["shortfall"] in {"0", "0.0000"}
    assert Decimal(match["available"]) == Decimal("4")
    assert any(loc["id"] == location_id for loc in match["locations"])

    filtered = client.get(
        "/inventory",
        headers=headers,
        params={"storage_location_id": location_id, "sort": "value"},
    )
    assert filtered.status_code == 200
    assert any(row["food_item_id"] == item_id for row in filtered.json()["items"])

    detail = client.get(f"/inventory/{item_id}", headers=headers)
    assert detail.status_code == 200
    body = detail.json()
    assert len(body["lots"]) == 1
    assert body["lots"][0]["expiration_date"] == "2026-08-20"
    assert body["recent_transactions"][0]["transaction_type"] == "purchase"
    assert "unit_cost" in body["lots"][0]

    txns = client.get(f"/inventory/{item_id}/transactions", headers=headers)
    assert txns.status_code == 200
    assert txns.json()["total"] >= 1
    assert txns.json()["items"][0]["transaction_type"] == "purchase"


def test_adjust_increase_decrease_and_unit_mismatch() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    _, item_id = _produce_and_item(headers)

    up = client.post(
        "/inventory/adjustments",
        headers=headers,
        json={
            "food_item_id": item_id,
            "quantity_delta": "3",
            "canonical_unit": "lb",
            "reason": "Found extra",
        },
    )
    assert up.status_code == 201
    assert Decimal(up.json()["actual"]) == Decimal("3")
    assert Decimal(up.json()["value"]) == Decimal("0")

    down = client.post(
        "/inventory/adjustments",
        headers=headers,
        json={
            "food_item_id": item_id,
            "quantity_delta": "-1",
            "canonical_unit": "lb",
            "reason": "Used",
        },
    )
    assert down.status_code == 201
    assert Decimal(down.json()["actual"]) == Decimal("2")
    assert len(down.json()["fifo_breakdown"]) == 1

    mismatch = client.post(
        "/inventory/adjustments",
        headers=headers,
        json={
            "food_item_id": item_id,
            "quantity_delta": "-1",
            "canonical_unit": "cup",
            "reason": "Used",
        },
    )
    assert mismatch.status_code == 400

    short = client.post(
        "/inventory/adjustments",
        headers=headers,
        json={
            "food_item_id": item_id,
            "quantity_delta": "-50",
            "canonical_unit": "lb",
            "reason": "Used",
        },
    )
    assert short.status_code == 400
    assert short.json()["detail"]["code"] == "insufficient_inventory"
    detail = client.get(f"/inventory/{item_id}", headers=headers).json()
    assert Decimal(detail["actual"]) == Decimal("2")


def test_waste_and_household_isolation() -> None:
    token_a = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    token_b = _create_isolated_user()
    headers_a = _headers(token_a)
    headers_b = _headers(token_b)
    _, item_id = _produce_and_item(headers_a)

    client.post(
        "/inventory/lots",
        headers=headers_a,
        json={
            "food_item_id": item_id,
            "original_quantity": "2",
            "total_purchase_cost": "8",
            "canonical_unit": "lb",
            "purchase_date": str(date.today()),
        },
    )
    wasted = client.post(
        "/inventory/waste",
        headers=headers_a,
        json={
            "food_item_id": item_id,
            "quantity": "1",
            "canonical_unit": "lb",
            "reason": "Spoiled",
        },
    )
    assert wasted.status_code == 201
    assert Decimal(wasted.json()["cost_wasted"]) == Decimal("4")
    assert wasted.json()["reason"] == "Spoiled"

    listed_b = client.get("/inventory", headers=headers_b)
    assert listed_b.status_code == 200
    assert item_id not in [row["food_item_id"] for row in listed_b.json()["items"]]

    hidden = client.get(f"/inventory/{item_id}", headers=headers_b)
    assert hidden.status_code == 404


def test_expiring_soon_route_not_shadowed() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    _, item_id = _produce_and_item(headers)
    soon = date.today() + timedelta(days=3)
    expired = date.today() - timedelta(days=1)

    client.post(
        "/inventory/lots",
        headers=headers,
        json={
            "food_item_id": item_id,
            "original_quantity": "1",
            "total_purchase_cost": "1",
            "canonical_unit": "lb",
            "purchase_date": str(date.today() - timedelta(days=10)),
            "expiration_date": str(soon),
        },
    )
    client.post(
        "/inventory/lots",
        headers=headers,
        json={
            "food_item_id": item_id,
            "original_quantity": "1",
            "total_purchase_cost": "1",
            "canonical_unit": "lb",
            "purchase_date": str(date.today() - timedelta(days=20)),
            "expiration_date": str(expired),
        },
    )

    response = client.get("/inventory/expiring-soon", headers=headers)
    assert response.status_code == 200
    groups = response.json()["items"]
    match = next(g for g in groups if g["food_item_id"] == item_id)
    dates = [lot["expiration_date"] for lot in match["lots"]]
    assert str(expired) in dates
    assert str(soon) in dates
    assert dates == sorted(dates)

    detail = client.get(f"/inventory/{item_id}", headers=headers).json()
    assert Decimal(detail["actual"]) == Decimal("2")
