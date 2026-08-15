from datetime import datetime
from decimal import Decimal
from typing import Annotated
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.inventory import Money


class RecipeIngredientCreate(BaseModel):
    food_item_id: uuid.UUID
    quantity: Money = Field(gt=0)
    unit: str = Field(min_length=1, max_length=32)
    notes: str | None = None
    sort_order: int = Field(ge=0)

    @field_validator("unit")
    @classmethod
    def strip_unit(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("unit is required")
        return stripped


class RecipeIngredientUpdate(BaseModel):
    id: uuid.UUID | None = None
    food_item_id: uuid.UUID
    quantity: Money = Field(gt=0)
    unit: str = Field(min_length=1, max_length=32)
    notes: str | None = None
    sort_order: int = Field(ge=0)

    @field_validator("unit")
    @classmethod
    def strip_unit(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("unit is required")
        return stripped


class RecipeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    instructions: str | None = None
    active: bool = True
    ingredients: list[RecipeIngredientCreate] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("name is required")
        return stripped


class RecipeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    instructions: str | None = None
    active: bool | None = None
    ingredients: list[RecipeIngredientUpdate] | None = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("name is required")
        return stripped


class RecipeIngredientRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    recipe_id: uuid.UUID
    food_item_id: uuid.UUID
    food_item_name: str
    canonical_unit: str
    quantity: Money
    unit: str
    notes: str | None
    sort_order: int


class RecipeListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    household_id: uuid.UUID
    name: str
    description: str | None
    active: bool
    ingredient_count: int
    estimated_total_cost: Money | None = None
    created_at: datetime
    updated_at: datetime


class RecipeListResponse(BaseModel):
    items: list[RecipeListItem]


class RecipeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    household_id: uuid.UUID
    name: str
    description: str | None
    instructions: str | None
    active: bool
    created_at: datetime
    updated_at: datetime
    ingredients: list[RecipeIngredientRead]


class RecipePreviewIngredient(BaseModel):
    recipe_ingredient_id: uuid.UUID
    food_item_id: uuid.UUID
    food_item_name: str
    quantity: Money
    unit: str
    required_canonical_qty: Money
    canonical_unit: str
    actual_qty: Money
    missing: bool
    estimated_cost: Money | None
    estimated: Annotated[bool, Field(description="Always true; costs are estimates.")] = True


class RecipePreviewRead(BaseModel):
    recipe_id: uuid.UUID
    estimated: bool = True
    estimated_total_cost: Money | None
    priced_ingredient_count: int
    missing_ingredient_count: int
    ingredients: list[RecipePreviewIngredient]
