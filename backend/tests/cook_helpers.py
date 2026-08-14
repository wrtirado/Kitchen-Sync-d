from datetime import date
from decimal import Decimal
import uuid

from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.main import app
from app.models import User
from app.models.meal_plan import MealType
from app.schemas.meal_plan import MealPlanInstanceCreate
from app.schemas.recipe import RecipeCreate, RecipeIngredientCreate
from app.services.categories import list_categories
from app.services.food_items import create_food_item
from app.services.household_seed import create_household
from app.services.inventory_lots import create_purchase_lot
from app.services.meal_plan import create_instance_from_template
from app.services.recipes import create_recipe
from tests.shopping_helpers import (
    isolated_headers,
    produce_item,
    recipe_with,
    plan_recipe,
)


client = TestClient(app)


def login(email: str, password: str) -> str:
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def headers_for(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def stock_lot(
    headers: dict[str, str],
    food_item_id: str,
    *,
    qty: str,
    cost: str,
    unit: str = "lb",
    purchase_date: str | None = None,
) -> str:
    created = client.post(
        "/inventory/lots",
        headers=headers,
        json={
            "food_item_id": food_item_id,
            "original_quantity": qty,
            "total_purchase_cost": cost,
            "canonical_unit": unit,
            "purchase_date": purchase_date or date.today().isoformat(),
        },
    )
    assert created.status_code == 201
    return created.json()["id"]


def make_cook_graph(
    *,
    onion_qty: str = "2",
    onion_stock: str = "4",
    onion_cost: str = "8",
    extra_lots: list[tuple[str, str]] | None = None,
):
    db = SessionLocal()
    household = create_household(db, f"Cook Home {uuid.uuid4()}")
    produce = next(c for c in list_categories(db, household.id) if c.name == "Produce")
    onion = create_food_item(
        db,
        household.id,
        name=f"Onion-{uuid.uuid4().hex[:6]}",
        category_id=produce.id,
        canonical_unit="lb",
    )
    user = User(
        household_id=household.id,
        email=f"cook-{uuid.uuid4()}@example.com",
        password_hash=hash_password("test-password-123"),
        active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    create_purchase_lot(
        db,
        household.id,
        user.id,
        food_item_id=onion.id,
        original_quantity=Decimal(onion_stock),
        total_purchase_cost=Decimal(onion_cost),
        canonical_unit="lb",
        purchase_date=date(2026, 8, 1),
    )
    for index, (qty, cost) in enumerate(extra_lots or [], start=1):
        create_purchase_lot(
            db,
            household.id,
            user.id,
            food_item_id=onion.id,
            original_quantity=Decimal(qty),
            total_purchase_cost=Decimal(cost),
            canonical_unit="lb",
            purchase_date=date(2026, 8, 1 + index),
        )
    recipe = create_recipe(
        db,
        household.id,
        RecipeCreate(
            name=f"Dish-{uuid.uuid4().hex[:6]}",
            ingredients=[
                RecipeIngredientCreate(
                    food_item_id=onion.id,
                    quantity=Decimal(onion_qty),
                    unit="lb",
                    sort_order=0,
                )
            ],
        ),
    )
    instance = create_instance_from_template(
        db,
        household.id,
        user.id,
        MealPlanInstanceCreate(
            recipe_id=recipe.id,
            planned_date=date.today(),
            meal_type=MealType.DINNER,
        ),
    )
    return db, household, user, onion, instance
