"""ORM models package.

Import model modules here so Alembic autogenerate sees full metadata.
"""

from app.db.session import Base
from app.models.category import FoodCategory
from app.models.cooked_meal import CookedMealCost, MealCorrection
from app.models.food_item import FoodItem
from app.models.grocery_trip import GroceryTrip
from app.models.household import Household, User
from app.models.inventory_lot import InventoryLot
from app.models.inventory_transaction import InventoryTransaction
from app.models.location import StorageLocation
from app.models.meal_plan import (
    MealPlanIngredient,
    MealPlanInstance,
    MealPlanStatus,
    MealType,
)
from app.models.recipe import Recipe, RecipeIngredient
from app.models.shopping_list import ShoppingListItem, ShoppingListSourceType

__all__ = [
    "Base",
    "CookedMealCost",
    "FoodCategory",
    "FoodItem",
    "GroceryTrip",
    "Household",
    "InventoryLot",
    "InventoryTransaction",
    "MealCorrection",
    "MealPlanIngredient",
    "MealPlanInstance",
    "MealPlanStatus",
    "MealType",
    "Recipe",
    "RecipeIngredient",
    "ShoppingListItem",
    "ShoppingListSourceType",
    "StorageLocation",
    "User",
]
