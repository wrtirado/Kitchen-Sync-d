"""ORM models package.

Import model modules here so Alembic autogenerate sees full metadata.
"""

from app.db.session import Base
from app.models.category import FoodCategory
from app.models.food_item import FoodItem
from app.models.household import Household, User
from app.models.location import StorageLocation

__all__ = [
    "Base",
    "FoodCategory",
    "FoodItem",
    "Household",
    "StorageLocation",
    "User",
]
