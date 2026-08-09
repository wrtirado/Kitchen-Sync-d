from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field


class FoodCategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    household_id: uuid.UUID
    name: str
    sort_order: int
    active: bool
    created_at: datetime
    updated_at: datetime


class FoodCategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    sort_order: int | None = None
    active: bool = True


class FoodCategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    sort_order: int | None = None
    active: bool | None = None
