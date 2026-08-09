from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field


class FoodItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    household_id: uuid.UUID
    name: str
    category_id: uuid.UUID
    canonical_unit: str
    notes: str | None
    active: bool
    created_at: datetime
    updated_at: datetime


class FoodItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    category_id: uuid.UUID
    canonical_unit: str = Field(min_length=1, max_length=32)
    notes: str | None = None
    active: bool = True


class FoodItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    category_id: uuid.UUID | None = None
    canonical_unit: str | None = Field(default=None, min_length=1, max_length=32)
    notes: str | None = None
    active: bool | None = None
