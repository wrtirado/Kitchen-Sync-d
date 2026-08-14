from datetime import date
from decimal import Decimal
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import FoodItem, GroceryTrip, InventoryLot, InventoryTransaction, User
from app.services.household_seed import create_household
from app.services.units import convert_units


client = TestClient(app)
settings = get_settings()


def _login(email: str, password: str) -> str:
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create_isolated_user() -> tuple[str, uuid.UUID]:
    db = SessionLocal()
    try:
        household = create_household(db, f"Trip API Home {uuid.uuid4()}")
        password = "test-password-123"
        email = f"trip-other-{uuid.uuid4()}@example.com"
        user = User(
            household_id=household.id,
            email=email,
            password_hash=hash_password(password),
            active=True,
        )
        db.add(user)
        db.commit()
        household_id = household.id
    finally:
        db.close()
    return _login(email, password), household_id


def _produce_and_item(
    headers: dict[str, str],
    *,
    unit: str = "lb",
    name: str | None = None,
) -> tuple[str, str]:
    categories = client.get("/categories", headers=headers)
    produce = next(item for item in categories.json() if item["name"] == "Produce")
    created = client.post(
        "/food-items",
        headers=headers,
        json={
            "name": name or f"Onion-{uuid.uuid4().hex[:8]}",
            "category_id": produce["id"],
            "canonical_unit": unit,
        },
    )
    assert created.status_code == 201
    return produce["id"], created.json()["id"]


def _line(
    food_item_id: str,
    qty: str,
    price: str,
    *,
    unit: str | None = None,
    location_id: str | None = None,
    expiration: str | None = None,
    inline: dict | None = None,
) -> dict:
    payload: dict = {
        "actual_qty": qty,
        "actual_total_price": price,
    }
    if food_item_id:
        payload["food_item_id"] = food_item_id
    if inline is not None:
        payload["inline_food_item"] = inline
        payload.pop("food_item_id", None)
    if unit is not None:
        payload["quantity_unit"] = unit
    if location_id is not None:
        payload["storage_location_id"] = location_id
    if expiration is not None:
        payload["expiration_date"] = expiration
    return payload


def test_grocery_trips_require_authentication() -> None:
    assert client.get("/grocery-trips").status_code == 401
    assert client.post("/grocery-trips", json={}).status_code == 401


def test_create_list_detail_trip_happy_path() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    _cat, item_a = _produce_and_item(headers, name=f"TripA-{uuid.uuid4().hex[:6]}")
    _cat, item_b = _produce_and_item(headers, name=f"TripB-{uuid.uuid4().hex[:6]}")
    locations = client.get("/locations", headers=headers).json()
    location_id = locations[0]["id"]

    created = client.post(
        "/grocery-trips",
        headers=headers,
        json={
            "store": "Costco",
            "purchase_date": date.today().isoformat(),
            "notes": "Weekly run",
            "prefill_source": None,
            "purchase_lines": [
                {},
                _line(item_a, "2", "8.00", location_id=location_id),
                _line(item_b, "1", "3.50"),
            ],
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["store"] == "Costco"
    assert body["line_count"] == 2
    assert Decimal(body["total_cost"]) == Decimal("11.50")
    assert len(body["lots"]) == 2
    trip_id = body["id"]

    listed = client.get("/grocery-trips", headers=headers)
    assert listed.status_code == 200
    ids = [item["id"] for item in listed.json()["items"]]
    assert trip_id in ids
    match = next(item for item in listed.json()["items"] if item["id"] == trip_id)
    assert match["store"] == "Costco"
    assert match["line_count"] == 2

    detail = client.get(f"/grocery-trips/{trip_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["id"] == trip_id
    lots = detail.json()["lots"]
    assert len(lots) == 2
    for lot in lots:
        assert lot["grocery_trip_id"] == trip_id
        assert Decimal(lot["original_quantity"]) == Decimal(lot["remaining_quantity"])
        qty = Decimal(lot["original_quantity"])
        cost = Decimal(lot["total_purchase_cost"])
        assert Decimal(lot["unit_cost"]) == cost / qty

    inventory = client.get(f"/inventory/{item_a}", headers=headers)
    assert inventory.status_code == 200
    assert Decimal(inventory.json()["actual"]) == Decimal("2")
    assert Decimal(inventory.json()["value"]) == Decimal("8.00")


def test_unit_conversion_on_trip_entry(monkeypatch) -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    _cat, item_id = _produce_and_item(headers, unit="lb")

    calls: list[tuple] = []
    original = convert_units

    def spy(amount, from_unit, to_unit):
        calls.append((amount, from_unit, to_unit))
        return original(amount, from_unit, to_unit)

    monkeypatch.setattr("app.services.grocery_trips.convert_units", spy)

    created = client.post(
        "/grocery-trips",
        headers=headers,
        json={
            "store": "H-E-B",
            "purchase_date": date.today().isoformat(),
            "purchase_lines": [_line(item_id, "16", "4.00", unit="oz")],
        },
    )
    assert created.status_code == 201, created.text
    lot = created.json()["lots"][0]
    expected = convert_units(Decimal("16"), "oz", "lb")
    assert Decimal(lot["original_quantity"]) == expected
    assert lot["canonical_unit"] == "lb"
    assert any(call[1] == "oz" and call[2] == "lb" for call in calls)


def test_inline_food_item_creation_in_same_transaction() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    categories = client.get("/categories", headers=headers).json()
    produce = next(item for item in categories if item["name"] == "Produce")
    name = f"Inline-{uuid.uuid4().hex[:8]}"

    created = client.post(
        "/grocery-trips",
        headers=headers,
        json={
            "store": "Aldi",
            "purchase_date": date.today().isoformat(),
            "purchase_lines": [
                _line(
                    "",
                    "3",
                    "6.00",
                    inline={
                        "name": name,
                        "category_id": produce["id"],
                        "canonical_unit": "each",
                    },
                )
            ],
        },
    )
    assert created.status_code == 201, created.text
    lot = created.json()["lots"][0]
    items = client.get("/food-items", headers=headers).json()
    match = next(item for item in items if item["name"] == name)
    assert lot["food_item_id"] == match["id"]
    assert match["canonical_unit"] == "each"


def test_invalid_inline_food_item_rolls_back_entire_trip() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    _cat, existing_id = _produce_and_item(headers)
    db = SessionLocal()
    try:
        trips_before = db.scalar(select(func.count()).select_from(GroceryTrip)) or 0
        lots_before = db.scalar(select(func.count()).select_from(InventoryLot)) or 0
        items_before = db.scalar(select(func.count()).select_from(FoodItem)) or 0
    finally:
        db.close()

    created = client.post(
        "/grocery-trips",
        headers=headers,
        json={
            "store": "Kroger",
            "purchase_date": date.today().isoformat(),
            "purchase_lines": [
                _line(existing_id, "1", "2.00"),
                _line(
                    "",
                    "1",
                    "1.00",
                    inline={
                        "name": "BadInline",
                        "category_id": str(uuid.uuid4()),
                        "canonical_unit": "lb",
                    },
                ),
            ],
        },
    )
    assert created.status_code == 400, created.text

    db = SessionLocal()
    try:
        assert (db.scalar(select(func.count()).select_from(GroceryTrip)) or 0) == trips_before
        assert (db.scalar(select(func.count()).select_from(InventoryLot)) or 0) == lots_before
        assert (db.scalar(select(func.count()).select_from(FoodItem)) or 0) == items_before
        assert db.scalar(select(FoodItem).where(FoodItem.name == "BadInline")) is None
    finally:
        db.close()


def test_mid_transaction_failure_rolls_back_everything(monkeypatch) -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    _cat, item_a = _produce_and_item(headers, name=f"FailA-{uuid.uuid4().hex[:6]}")
    _cat, item_b = _produce_and_item(headers, name=f"FailB-{uuid.uuid4().hex[:6]}")

    db = SessionLocal()
    try:
        trips_before = int(db.scalar(select(func.count()).select_from(GroceryTrip)) or 0)
        lots_before = int(db.scalar(select(func.count()).select_from(InventoryLot)) or 0)
        txns_before = int(
            db.scalar(select(func.count()).select_from(InventoryTransaction)) or 0
        )
    finally:
        db.close()

    def boom(index: int) -> None:
        if index >= 0:
            raise RuntimeError("injected failure")

    monkeypatch.setattr("app.services.grocery_trips._after_line_written", boom)

    with pytest.raises(RuntimeError, match="injected failure"):
        client.post(
            "/grocery-trips",
            headers=headers,
            json={
                "store": "FailMart",
                "purchase_date": date.today().isoformat(),
                "purchase_lines": [
                    _line(item_a, "1", "1.00"),
                    _line(item_b, "2", "2.00"),
                ],
            },
        )

    db = SessionLocal()
    try:
        assert int(db.scalar(select(func.count()).select_from(GroceryTrip)) or 0) == trips_before
        assert int(db.scalar(select(func.count()).select_from(InventoryLot)) or 0) == lots_before
        assert (
            int(db.scalar(select(func.count()).select_from(InventoryTransaction)) or 0)
            == txns_before
        )
        assert db.scalar(select(GroceryTrip).where(GroceryTrip.store == "FailMart")) is None
    finally:
        db.close()


def test_household_isolation_and_validation() -> None:
    token_a = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    token_b, _household_b = _create_isolated_user()
    headers_a = _headers(token_a)
    headers_b = _headers(token_b)
    _cat, item_id = _produce_and_item(headers_a)

    missing = client.post(
        "/grocery-trips",
        headers=headers_a,
        json={"purchase_lines": [_line(item_id, "1", "1.00")]},
    )
    assert missing.status_code == 422

    zero = client.post(
        "/grocery-trips",
        headers=headers_a,
        json={
            "store": "X",
            "purchase_date": date.today().isoformat(),
            "purchase_lines": [_line(item_id, "0", "1.00")],
        },
    )
    assert zero.status_code == 422

    empty_only = client.post(
        "/grocery-trips",
        headers=headers_a,
        json={
            "store": "X",
            "purchase_date": date.today().isoformat(),
            "purchase_lines": [{}],
        },
    )
    assert empty_only.status_code == 400

    created = client.post(
        "/grocery-trips",
        headers=headers_a,
        json={
            "store": "Private Store",
            "purchase_date": date.today().isoformat(),
            "purchase_lines": [_line(item_id, "1", "5.00")],
        },
    )
    assert created.status_code == 201
    trip_id = created.json()["id"]

    listed_b = client.get("/grocery-trips", headers=headers_b)
    assert listed_b.status_code == 200
    assert trip_id not in [item["id"] for item in listed_b.json()["items"]]

    detail_b = client.get(f"/grocery-trips/{trip_id}", headers=headers_b)
    assert detail_b.status_code == 404


def test_shopping_checkoff_does_not_create_inventory() -> None:
    token = _login(settings.seed_user_1_email, settings.seed_user_1_password)
    headers = _headers(token)
    db = SessionLocal()
    try:
        lots_before = int(db.scalar(select(func.count()).select_from(InventoryLot)) or 0)
        txns_before = int(
            db.scalar(select(func.count()).select_from(InventoryTransaction)) or 0
        )
    finally:
        db.close()

    response = client.post(
        "/shopping/items/checkoff",
        headers=headers,
        json={"item_id": str(uuid.uuid4()), "checked": True},
    )
    assert response.status_code in (404, 405, 422)

    db = SessionLocal()
    try:
        assert int(db.scalar(select(func.count()).select_from(InventoryLot)) or 0) == lots_before
        assert (
            int(db.scalar(select(func.count()).select_from(InventoryTransaction)) or 0)
            == txns_before
        )
    finally:
        db.close()
