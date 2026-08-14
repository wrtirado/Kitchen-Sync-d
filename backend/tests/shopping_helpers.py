from datetime import date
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


def login(email: str, password: str) -> str:
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def headers_for(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def seed_headers() -> dict[str, str]:
    return headers_for(login(settings.seed_user_1_email, settings.seed_user_1_password))


def isolated_headers() -> dict[str, str]:
    db = SessionLocal()
    try:
        household = create_household(db, f"Shop Home {uuid.uuid4()}")
        password = "test-password-123"
        email = f"shop-other-{uuid.uuid4()}@example.com"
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
    return headers_for(login(email, password))


def produce_item(
    headers: dict[str, str],
    *,
    unit: str = "lb",
    name: str | None = None,
) -> str:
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


def recipe_with(
    headers: dict[str, str],
    food_item_id: str,
    *,
    qty: str = "2",
    unit: str = "lb",
    extra: list[tuple[str, str, str]] | None = None,
) -> str:
    ingredients = [
        {
            "food_item_id": food_item_id,
            "quantity": qty,
            "unit": unit,
            "sort_order": 0,
        }
    ]
    for index, (item_id, extra_qty, extra_unit) in enumerate(extra or [], start=1):
        ingredients.append(
            {
                "food_item_id": item_id,
                "quantity": extra_qty,
                "unit": extra_unit,
                "sort_order": index,
            }
        )
    created = client.post(
        "/recipes",
        headers=headers,
        json={
            "name": f"Dish-{uuid.uuid4().hex[:6]}",
            "ingredients": ingredients,
        },
    )
    assert created.status_code == 201
    return created.json()["id"]


def plan_recipe(headers: dict[str, str], recipe_id: str, *, meal_type: str = "DINNER") -> str:
    created = client.post(
        "/meal-plan/instances",
        headers=headers,
        json={
            "recipe_id": recipe_id,
            "planned_date": date.today().isoformat(),
            "meal_type": meal_type,
        },
    )
    assert created.status_code == 201
    return created.json()["id"]


def shopping_items(headers: dict[str, str]) -> list[dict]:
    response = client.get("/shopping-list", headers=headers)
    assert response.status_code == 200
    return response.json()["items"]


def qty(value: object) -> Decimal:
    return Decimal(str(value))
