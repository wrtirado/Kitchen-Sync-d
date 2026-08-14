"""Phase 3 acceptance: lots, FIFO, aggregates, waste, isolation, decimals."""

from datetime import date
from decimal import Decimal
import uuid

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


client = TestClient(app)
settings = get_settings()


def _headers() -> dict[str, str]:
    token = client.post(
        "/auth/login",
        json={
            "email": settings.seed_user_1_email,
            "password": settings.seed_user_1_password,
        },
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_phase3_acceptance_inventory_workflow() -> None:
    headers = _headers()
    produce = next(
        item
        for item in client.get("/categories", headers=headers).json()
        if item["name"] == "Produce"
    )
    item = client.post(
        "/food-items",
        headers=headers,
        json={
            "name": f"Acceptance-{uuid.uuid4().hex[:8]}",
            "category_id": produce["id"],
            "canonical_unit": "lb",
        },
    ).json()
    item_id = item["id"]

    first = client.post(
        "/inventory/lots",
        headers=headers,
        json={
            "food_item_id": item_id,
            "original_quantity": "2",
            "total_purchase_cost": "4",
            "canonical_unit": "lb",
            "purchase_date": "2026-01-01",
        },
    )
    second = client.post(
        "/inventory/lots",
        headers=headers,
        json={
            "food_item_id": item_id,
            "original_quantity": "3",
            "total_purchase_cost": "9",
            "canonical_unit": "lb",
            "purchase_date": "2026-02-01",
        },
    )
    assert first.status_code == 201
    assert second.status_code == 201
    assert isinstance(first.json()["unit_cost"], str)

    listed = client.get("/inventory", headers=headers).json()["items"]
    row = next(r for r in listed if r["food_item_id"] == item_id)
    assert Decimal(row["actual"]) == Decimal("5")
    assert Decimal(row["value"]) == Decimal("13")
    assert Decimal(row["available"]) == Decimal("5")
    assert Decimal(row["shortfall"]) == Decimal("0")

    decrease = client.post(
        "/inventory/adjustments",
        headers=headers,
        json={
            "food_item_id": item_id,
            "quantity_delta": "-3",
            "canonical_unit": "lb",
            "reason": "Used",
        },
    )
    assert decrease.status_code == 201
    breakdown = decrease.json()["fifo_breakdown"]
    assert len(breakdown) == 2
    assert Decimal(breakdown[0]["quantity_consumed"]) == Decimal("2")
    assert Decimal(breakdown[0]["cost_consumed"]) == Decimal("4")
    assert Decimal(breakdown[1]["quantity_consumed"]) == Decimal("1")
    assert Decimal(breakdown[1]["cost_consumed"]) == Decimal("3")
    assert Decimal(decrease.json()["value"]) == Decimal("6")

    waste = client.post(
        "/inventory/waste",
        headers=headers,
        json={
            "food_item_id": item_id,
            "quantity": "1",
            "canonical_unit": "lb",
            "reason": "Discarded",
        },
    )
    assert waste.status_code == 201
    assert Decimal(waste.json()["cost_wasted"]) == Decimal("3")

    detail = client.get(f"/inventory/{item_id}", headers=headers).json()
    assert Decimal(detail["actual"]) == Decimal("1")
    assert any(lot["remaining_quantity"] in {"0", "0.0000", "0.00"} or Decimal(lot["remaining_quantity"]) == 0 for lot in detail["lots"])
    types = {txn["transaction_type"] for txn in detail["recent_transactions"]}
    assert "purchase" in types
    assert "manual_adjustment" in types
    assert "waste" in types

    too_much = client.post(
        "/inventory/adjustments",
        headers=headers,
        json={
            "food_item_id": item_id,
            "quantity_delta": "-50",
            "canonical_unit": "lb",
            "reason": "Used",
        },
    )
    assert too_much.status_code == 400
    still = client.get(f"/inventory/{item_id}", headers=headers).json()
    assert Decimal(still["actual"]) == Decimal("1")
    assert Decimal(still["actual"]) >= 0
