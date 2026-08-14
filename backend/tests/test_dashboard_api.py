from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.dashboard import DashboardResponse, MetricLabel
from tests.cook_helpers import isolated_headers, produce_item, recipe_with, plan_recipe, stock_lot


client = TestClient(app)

REQUIRED_KEYS = {
    "inventory_value",
    "purchases",
    "consumed",
    "waste",
    "planned_meal_cost",
    "additional_shopping",
    "planned_meals",
    "expiring_soon",
}


def test_dashboard_requires_auth() -> None:
    assert client.get("/dashboard").status_code == 401


def test_dashboard_default_period_and_shape() -> None:
    headers = isolated_headers()
    response = client.get("/dashboard", headers=headers)
    assert response.status_code == 200
    body = response.json()
    parsed = DashboardResponse.model_validate(body)
    assert parsed.period.requested.value == "current"
    for key in REQUIRED_KEYS:
        assert key in body
    assert parsed.inventory_value.label == MetricLabel.ACTUAL
    assert parsed.purchases.label == MetricLabel.ACTUAL
    assert parsed.consumed.label == MetricLabel.ACTUAL
    assert parsed.waste.label == MetricLabel.ACTUAL
    assert parsed.planned_meal_cost.label == MetricLabel.ESTIMATED
    assert parsed.additional_shopping.quantity_label == MetricLabel.SHORTFALL
    assert parsed.planned_meals.label == MetricLabel.ACTUAL
    assert parsed.expiring_soon.label == MetricLabel.ACTUAL


def test_invalid_period_rejected() -> None:
    headers = isolated_headers()
    response = client.get("/dashboard?period=next_quarter", headers=headers)
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["field"] == "period"
    assert detail["code"] == "invalid_period"


def test_last_week_changes_planned_count_only() -> None:
    headers = isolated_headers()
    onion = produce_item(headers)
    stock_lot(headers, onion, qty="4", cost="8")
    recipe_id = recipe_with(headers, onion, qty="1", unit="lb")
    plan_recipe(headers, recipe_id)

    current = client.get("/dashboard", headers=headers).json()
    last_week = client.get("/dashboard?period=last_week", headers=headers).json()
    last_month = client.get("/dashboard?period=last_month", headers=headers).json()

    assert current["planned_meals"]["value"] == 1
    assert last_week["planned_meals"]["value"] == 0
    assert current["purchases"]["value"] == last_week["purchases"]["value"]
    assert Decimal(current["purchases"]["value"]) == Decimal("8")
    assert Decimal(last_month["purchases"]["value"]) == Decimal("0")
    assert last_month["planned_meals"]["value"] == 1
    assert current["inventory_value"]["value"] == last_month["inventory_value"]["value"]


def test_estimated_cash_never_labeled_actual() -> None:
    headers = isolated_headers()
    onion = produce_item(headers)
    recipe_id = recipe_with(headers, onion, qty="2", unit="lb")
    plan_recipe(headers, recipe_id)
    body = client.get("/dashboard", headers=headers).json()
    shopping = body["additional_shopping"]
    assert Decimal(shopping["quantity"]) == Decimal("2")
    assert shopping["quantity_label"] == "Shortfall"
    assert shopping["estimated_cash"] is None
    assert shopping["cash_label"] is None
    assert body["planned_meal_cost"]["label"] == "Estimated"
    assert Decimal(body["planned_meal_cost"]["breakdown"]["unresolved_shortfall_qty"]) == Decimal("2")
