from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.inventory import Money


class HouseholdRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    weekly_food_budget: Money | None = None
    created_at: datetime


class HouseholdBudgetUpdate(BaseModel):
    weekly_food_budget: Money | None = Field(ge=0)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    household_id: uuid.UUID
    email: EmailStr
    active: bool
    created_at: datetime


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    household_id: uuid.UUID | None = None


class HouseholdCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
