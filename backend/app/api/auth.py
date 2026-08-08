from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_current_user_optional
from app.db.session import get_db
from app.models import User
from app.schemas.auth import LoginRequest, LoginResponse, LogoutResponse, MeResponse
from app.schemas.household import HouseholdRead, UserRead
from app.services.auth import (
    InactiveUserError,
    InvalidCredentialsError,
    login as login_user,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    try:
        result = login_user(db, payload.email, payload.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    except InactiveUserError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    return LoginResponse(
        access_token=result.access_token,
        token_type=result.token_type,
        user=UserRead.model_validate(result.user),
        household_id=result.user.household_id,
    )


@router.get("/me", response_model=MeResponse)
def me(current_user: User = Depends(get_current_user)) -> MeResponse:
    household = None
    if current_user.household is not None:
        household = HouseholdRead.model_validate(current_user.household)

    return MeResponse(
        user=UserRead.model_validate(current_user),
        household_id=current_user.household_id,
        household=household,
    )


@router.post("/logout", response_model=LogoutResponse)
def logout(
    _current_user: User | None = Depends(get_current_user_optional),
) -> LogoutResponse:
    # JWT auth is stateless; clients discard the token. This endpoint stays
    # idempotent so the frontend can always call it safely.
    return LogoutResponse()
