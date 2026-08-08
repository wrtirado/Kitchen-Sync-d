import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.household import HouseholdRead, UserRead


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead
    household_id: uuid.UUID


class MeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user: UserRead
    household_id: uuid.UUID
    household: HouseholdRead | None = None


class LogoutResponse(BaseModel):
    detail: str = "Logged out"
