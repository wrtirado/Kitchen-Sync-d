from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.categories import router as categories_router
from app.api.dashboard import router as dashboard_router
from app.api.food_items import router as food_items_router
from app.api.grocery_trips import router as grocery_trips_router
from app.api.health import router as health_router
from app.api.household import router as household_router
from app.api.inventory import router as inventory_router
from app.api.locations import router as locations_router
from app.api.meal_plan import router as meal_plan_router
from app.api.recipes import router as recipes_router
from app.api.shopping_list import router as shopping_list_router
from app.api.units import router as units_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(household_router)
api_router.include_router(dashboard_router)
api_router.include_router(categories_router)
api_router.include_router(locations_router)
api_router.include_router(food_items_router)
api_router.include_router(units_router)
api_router.include_router(inventory_router)
api_router.include_router(grocery_trips_router)
api_router.include_router(recipes_router)
api_router.include_router(meal_plan_router)
api_router.include_router(shopping_list_router)
