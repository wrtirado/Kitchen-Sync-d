from datetime import datetime
from decimal import Decimal
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.shopping_list import ShoppingListSourceType
from app.schemas.inventory import Money


class ShoppingListItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    household_id: uuid.UUID
    food_item_id: uuid.UUID
    food_item_name: str
    source_type: ShoppingListSourceType
    required_quantity: Money
    unit: str
    manual_quantity: Money | None
    checked: bool
    notes: str | None
    created_at: datetime
    updated_at: datetime


class ShoppingListResponse(BaseModel):
    items: list[ShoppingListItemRead]


class ShoppingListManualCreate(BaseModel):
    food_item_id: uuid.UUID
    required_quantity: Money = Field(gt=0)
    unit: str = Field(min_length=1, max_length=32)
    manual_quantity: Money | None = Field(default=None, gt=0)
    notes: str | None = None


class ShoppingListItemUpdate(BaseModel):
    required_quantity: Money | None = Field(default=None, gt=0)
    unit: str | None = Field(default=None, min_length=1, max_length=32)
    manual_quantity: Money | None = Field(default=None, gt=0)
    notes: str | None = None
    checked: bool | None = None


class ShoppingListPrefillTripItem(BaseModel):
    food_item_id: uuid.UUID
    food_item_name: str
    planned_qty: Money
    unit: str
    checked: bool
    notes: str | None


class ShoppingListPrefillTripResponse(BaseModel):
    items: list[ShoppingListPrefillTripItem]
