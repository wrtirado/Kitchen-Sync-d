"""Pydantic request/response schemas."""

from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    MeResponse,
    TokenResponse,
)
from app.schemas.dashboard import (
    DashboardPeriod,
    DashboardResponse,
    MetricLabel,
)
from app.schemas.category import (
    FoodCategoryCreate,
    FoodCategoryRead,
    FoodCategoryUpdate,
)
from app.schemas.food_item import (
    FoodItemCreate,
    FoodItemRead,
    FoodItemUpdate,
)
from app.schemas.grocery_trip import (
    GroceryTripCreate,
    GroceryTripListResponse,
    GroceryTripRead,
)
from app.schemas.household import (
    HouseholdBudgetUpdate,
    HouseholdCreate,
    HouseholdRead,
    UserCreate,
    UserRead,
)
from app.schemas.inventory import (
    ExpiringSoonResponse,
    InventoryAdjustmentCreate,
    InventoryAdjustmentRead,
    InventoryDetailResponse,
    InventoryListResponse,
    InventoryLotCreate,
    InventoryLotRead,
    InventoryTransactionRead,
    InventoryWasteCreate,
    InventoryWasteRead,
)
from app.schemas.meal_plan import (
    MealPlanDeleteResponse,
    MealPlanInstanceCreate,
    MealPlanInstanceRead,
    MealPlanInstanceUpdate,
    MealPlanWeekResponse,
)
from app.schemas.shopping_list import (
    ShoppingListItemRead,
    ShoppingListResponse,
)
from app.schemas.recipe import (
    RecipeCreate,
    RecipeListResponse,
    RecipePreviewRead,
    RecipeRead,
    RecipeUpdate,
)
from app.schemas.location import (
    StorageLocationCreate,
    StorageLocationRead,
    StorageLocationTreeNode,
    StorageLocationUpdate,
)
from app.schemas.units import (
    CanonicalUnitValidationResult,
    FieldErrorDetail,
    UnitCatalogResponse,
    ValidateCanonicalUnitRequest,
    ValidateUnitCompatibilityRequest,
)

__all__ = [
    "CanonicalUnitValidationResult",
    "DashboardPeriod",
    "DashboardResponse",
    "MetricLabel",
    "ExpiringSoonResponse",
    "FieldErrorDetail",
    "FoodCategoryCreate",
    "FoodCategoryRead",
    "FoodCategoryUpdate",
    "FoodItemCreate",
    "FoodItemRead",
    "FoodItemUpdate",
    "GroceryTripCreate",
    "GroceryTripListResponse",
    "GroceryTripRead",
    "HouseholdBudgetUpdate",
    "HouseholdCreate",
    "HouseholdRead",
    "InventoryAdjustmentCreate",
    "InventoryAdjustmentRead",
    "InventoryDetailResponse",
    "InventoryListResponse",
    "InventoryLotCreate",
    "InventoryLotRead",
    "InventoryTransactionRead",
    "InventoryWasteCreate",
    "InventoryWasteRead",
    "LoginRequest",
    "LoginResponse",
    "MealPlanDeleteResponse",
    "MealPlanInstanceCreate",
    "MealPlanInstanceRead",
    "MealPlanInstanceUpdate",
    "MealPlanWeekResponse",
    "LogoutResponse",
    "MeResponse",
    "RecipeCreate",
    "RecipeListResponse",
    "RecipePreviewRead",
    "RecipeRead",
    "RecipeUpdate",
    "ShoppingListItemRead",
    "ShoppingListResponse",
    "StorageLocationCreate",
    "StorageLocationRead",
    "StorageLocationTreeNode",
    "StorageLocationUpdate",
    "TokenResponse",
    "UnitCatalogResponse",
    "UserCreate",
    "UserRead",
    "ValidateCanonicalUnitRequest",
    "ValidateUnitCompatibilityRequest",
]
