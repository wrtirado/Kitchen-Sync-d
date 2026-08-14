"""PRD 21-point closed-loop acceptance. Dashboard KPIs match domain records."""

from datetime import date, timedelta
from decimal import Decimal
import os
import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import User
from app.services.household_seed import create_household


client = TestClient(app)


def _login(email: str, password: str) -> dict[str, str]:
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _two_user_household() -> tuple[dict[str, str], dict[str, str], uuid.UUID]:
    db = SessionLocal()
    try:
        household = create_household(db, f"MVP {uuid.uuid4()}")
        password = "mvp-pass-123"
        email_a = f"mvp-a-{uuid.uuid4()}@example.com"
        email_b = f"mvp-b-{uuid.uuid4()}@example.com"
        db.add(
            User(
                household_id=household.id,
                email=email_a,
                password_hash=hash_password(password),
                active=True,
            )
        )
        db.add(
            User(
                household_id=household.id,
                email=email_b,
                password_hash=hash_password(password),
                active=True,
            )
        )
        db.commit()
        household_id = household.id
    finally:
        db.close()
    return _login(email_a, password), _login(email_b, password), household_id


def test_mvp_closed_loop_dashboard_agrees_with_domain() -> None:
    headers_a, headers_b, _household_id = _two_user_household()

    me_a = client.get("/auth/me", headers=headers_a)
    me_b = client.get("/auth/me", headers=headers_b)
    assert me_a.status_code == 200
    assert me_b.status_code == 200
    assert me_a.json()["household_id"] == me_b.json()["household_id"]

    categories = client.get("/categories", headers=headers_a)
    locations = client.get("/locations", headers=headers_a)
    assert categories.status_code == 200
    assert locations.status_code == 200
    produce = next(row for row in categories.json() if row["name"] == "Produce")
    location_id = locations.json()[0]["id"]

    renamed = client.patch(
        f"/categories/{produce['id']}",
        headers=headers_a,
        json={"name": "Produce"},
    )
    assert renamed.status_code == 200

    onion = client.post(
        "/food-items",
        headers=headers_a,
        json={
            "name": f"Onion-{uuid.uuid4().hex[:6]}",
            "category_id": produce["id"],
            "canonical_unit": "lb",
        },
    )
    assert onion.status_code == 201
    onion_id = onion.json()["id"]

    soon = (date.today() + timedelta(days=3)).isoformat()
    trip = client.post(
        "/grocery-trips",
        headers=headers_a,
        json={
            "store": "MVP Mart",
            "purchase_date": date.today().isoformat(),
            "purchase_lines": [
                {
                    "food_item_id": onion_id,
                    "actual_qty": "4",
                    "actual_total_price": "8.00",
                    "quantity_unit": "lb",
                    "storage_location_id": location_id,
                    "expiration_date": soon,
                }
            ],
        },
    )
    assert trip.status_code == 201, trip.text
    assert len(trip.json()["lots"]) == 1
    assert Decimal(trip.json()["lots"][0]["original_quantity"]) == Decimal("4")

    inventory = client.get(f"/inventory/{onion_id}", headers=headers_a)
    assert inventory.status_code == 200
    assert Decimal(inventory.json()["actual"]) == Decimal("4")
    assert Decimal(inventory.json()["value"]) == Decimal("8")

    recipe = client.post(
        "/recipes",
        headers=headers_a,
        json={
            "name": "Onion skillet",
            "ingredients": [
                {
                    "food_item_id": onion_id,
                    "quantity": "6",
                    "unit": "lb",
                    "sort_order": 0,
                }
            ],
        },
    )
    assert recipe.status_code == 201
    recipe_id = recipe.json()["id"]

    planned = client.post(
        "/meal-plan/instances",
        headers=headers_a,
        json={
            "recipe_id": recipe_id,
            "planned_date": date.today().isoformat(),
            "meal_type": "DINNER",
        },
    )
    assert planned.status_code == 201
    instance_id = planned.json()["id"]
    impact = next(
        row for row in planned.json()["impact"] if row["food_item_id"] == onion_id
    )
    assert Decimal(impact["allocated"]) == Decimal("6")
    assert Decimal(impact["shortfall"]) == Decimal("2")

    shopping = client.get("/shopping-list", headers=headers_a)
    derived = [
        row
        for row in shopping.json()["items"]
        if row["food_item_id"] == onion_id and row["source_type"] == "MEAL_PLAN_DERIVED"
    ]
    assert len(derived) == 1
    assert Decimal(derived[0]["required_quantity"]) == Decimal("2")

    restock = client.post(
        "/grocery-trips",
        headers=headers_b,
        json={
            "store": "Later Mart",
            "purchase_date": date.today().isoformat(),
            "purchase_lines": [
                {
                    "food_item_id": onion_id,
                    "actual_qty": "3",
                    "actual_total_price": "9.00",
                    "quantity_unit": "lb",
                }
            ],
        },
    )
    assert restock.status_code == 201
    after_shop = client.get("/shopping-list", headers=headers_a)
    assert all(
        not (
            row["food_item_id"] == onion_id
            and row["source_type"] == "MEAL_PLAN_DERIVED"
        )
        for row in after_shop.json()["items"]
    )
    stocked = client.get(f"/inventory/{onion_id}", headers=headers_a)
    assert Decimal(stocked.json()["actual"]) == Decimal("7")
    assert Decimal(stocked.json()["shortfall"]) == Decimal("0")
    assert Decimal(stocked.json()["value"]) == Decimal("17")

    detail = client.get(f"/meal-plan/instances/{instance_id}", headers=headers_a)
    ingredient_id = detail.json()["ingredients"][0]["id"]
    edited = client.patch(
        f"/meal-plan/instances/{instance_id}",
        headers=headers_a,
        json={
            "ingredients": [
                {
                    "id": ingredient_id,
                    "food_item_id": onion_id,
                    "quantity": "5",
                    "unit": "lb",
                    "sort_order": 0,
                }
            ]
        },
    )
    assert edited.status_code == 200
    assert Decimal(edited.json()["ingredients"][0]["quantity"]) == Decimal("5")

    cooked = client.post(
        f"/meal-plan/instances/{instance_id}/cook",
        headers=headers_a,
        json={
            "ingredients": [
                {"food_item_id": onion_id, "quantity": "5", "unit": "lb"}
            ]
        },
    )
    assert cooked.status_code == 200, cooked.text
    assert cooked.json()["instance"]["status"] == "COOKED"
    # FIFO: 4 lb @ $2 + 1 lb @ $3 = $11
    assert Decimal(cooked.json()["total_actual_cost"]) == Decimal("11")

    history = client.get(f"/meal-plan/cooked/{instance_id}", headers=headers_a)
    assert history.status_code == 200
    assert Decimal(history.json()["total_actual_cost"]) == Decimal("11")
    assert history.json()["lot_events"]

    after_cook = client.get(f"/inventory/{onion_id}", headers=headers_a)
    assert Decimal(after_cook.json()["actual"]) == Decimal("2")
    assert Decimal(after_cook.json()["allocated"]) == Decimal("0")

    corrected = client.post(
        f"/meal-plan/instances/{instance_id}/correct",
        headers=headers_a,
        json={
            "ingredients": [
                {"food_item_id": onion_id, "quantity": "4", "unit": "lb"}
            ]
        },
    )
    assert corrected.status_code == 200, corrected.text
    # reverse 1 lb of later lot @ $3 → remaining 3 lb of $3 lot, cost 4*2=8
    assert Decimal(corrected.json()["total_actual_cost"]) == Decimal("8")

    waste = client.post(
        "/inventory/waste",
        headers=headers_a,
        json={
            "food_item_id": onion_id,
            "quantity": "1",
            "canonical_unit": "lb",
            "reason": "Spoiled",
        },
    )
    assert waste.status_code == 201
    assert Decimal(waste.json()["cost_wasted"]) == Decimal("3")

    expiring = client.get("/inventory/expiring-soon", headers=headers_a)
    assert expiring.status_code == 200
    # first lot remaining after cook+correct: 0 of the expiring 4lb lot (all consumed)
    # waste came from the later $3 lot. Expiring lot may be depleted.
    dash = client.get("/dashboard", headers=headers_a)
    assert dash.status_code == 200
    body = dash.json()

    inv = client.get(f"/inventory/{onion_id}", headers=headers_a).json()
    assert Decimal(body["inventory_value"]["value"]) == Decimal(inv["value"])
    assert Decimal(body["purchases"]["value"]) == Decimal("17")
    assert Decimal(body["consumed"]["value"]) == Decimal("8")
    assert Decimal(body["waste"]["value"]) == Decimal("3")
    assert body["purchases"]["label"] == "Actual"
    assert body["consumed"]["label"] == "Actual"
    assert body["planned_meal_cost"]["label"] == "Estimated"
    assert body["additional_shopping"]["quantity_label"] == "Shortfall"
    assert body["planned_meals"]["value"] == 0


def test_compose_health_contract() -> None:
    response = client.get("/health")
    assert response.status_code in {200, 503}
    assert "status" in response.json()
    assert "database" in response.json()
    if os.getenv("COMPOSE_SMOKE") == "1":
        assert response.status_code == 200
        assert response.json()["database"] == "connected"


@pytest.mark.skipif(os.getenv("COMPOSE_SMOKE") != "1", reason="opt-in compose smoke")
def test_compose_api_port_optional() -> None:
    import urllib.request

    with urllib.request.urlopen("http://localhost:8000/health", timeout=2) as resp:
        assert resp.status == 200
