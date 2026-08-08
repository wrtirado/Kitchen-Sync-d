from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class HouseholdRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    created_at: datetime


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
