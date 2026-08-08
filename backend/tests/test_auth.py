from datetime import timedelta
import uuid

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.db.session import SessionLocal
from app.models import Household, User
from app.api.deps import get_current_user
from app.services.auth import (
    InactiveUserError,
    InvalidCredentialsError,
    authenticate_user,
    create_user,
    ensure_seed_users,
    login,
)


def test_hash_and_verify_password_roundtrip() -> None:
    raw = "correct horse battery staple"
    hashed = hash_password(raw)

    assert hashed != raw
    assert verify_password(raw, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_hash_password_is_unique_per_call() -> None:
    raw = "same-password"
    assert hash_password(raw) != hash_password(raw)


def test_authenticate_and_login_success() -> None:
    db = SessionLocal()
    email = f"auth-ok-{uuid.uuid4()}@example.com"
    try:
        household = Household(name="Auth Home")
        db.add(household)
        db.flush()
        create_user(
            db,
            household_id=household.id,
            email=email,
            password="password123",
        )

        user = authenticate_user(db, email, "password123")
        assert user.email == email

        result = login(db, email, "password123")
        assert result.token_type == "bearer"
        claims = decode_access_token(result.access_token)
        assert claims["user_id"] == str(user.id)
        assert claims["household_id"] == str(household.id)
    finally:
        db.rollback()
        db.close()


def test_authenticate_rejects_bad_password_and_unknown_user() -> None:
    db = SessionLocal()
    email = f"auth-bad-{uuid.uuid4()}@example.com"
    try:
        household = Household(name="Auth Bad")
        db.add(household)
        db.flush()
        create_user(
            db,
            household_id=household.id,
            email=email,
            password="password123",
        )

        with pytest.raises(InvalidCredentialsError):
            authenticate_user(db, email, "nope")

        with pytest.raises(InvalidCredentialsError):
            authenticate_user(db, "missing@example.com", "password123")
    finally:
        db.rollback()
        db.close()


def test_authenticate_rejects_inactive_user() -> None:
    db = SessionLocal()
    email = f"auth-inactive-{uuid.uuid4()}@example.com"
    try:
        household = Household(name="Inactive Home")
        db.add(household)
        db.flush()
        create_user(
            db,
            household_id=household.id,
            email=email,
            password="password123",
            active=False,
        )

        with pytest.raises(InactiveUserError):
            authenticate_user(db, email, "password123")
    finally:
        db.rollback()
        db.close()


def test_token_roundtrip_and_rejection() -> None:
    user_id = uuid.uuid4()
    household_id = uuid.uuid4()
    token = create_access_token(user_id=user_id, household_id=household_id)
    claims = decode_access_token(token)
    assert claims["user_id"] == str(user_id)

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("not.a.token")

    expired = create_access_token(
        user_id=user_id,
        household_id=household_id,
        expires_delta=timedelta(seconds=-1),
    )
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(expired)


def test_get_current_user_dependency() -> None:
    db = SessionLocal()
    email = f"dep-{uuid.uuid4()}@example.com"
    try:
        household = Household(name="Dep Home")
        db.add(household)
        db.flush()
        user = create_user(
            db,
            household_id=household.id,
            email=email,
            password="password123",
        )
        token = create_access_token(user_id=user.id, household_id=household.id)
        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

        current = get_current_user(credentials=credentials, db=db)
        assert current.id == user.id

        with pytest.raises(HTTPException) as missing:
            get_current_user(credentials=None, db=db)
        assert missing.value.status_code == 401

        with pytest.raises(HTTPException) as invalid:
            get_current_user(
                credentials=HTTPAuthorizationCredentials(
                    scheme="Bearer",
                    credentials="bad.token.value",
                ),
                db=db,
            )
        assert invalid.value.status_code == 401
    finally:
        db.rollback()
        db.close()


def test_ensure_seed_users_creates_default_household_members() -> None:
    db = SessionLocal()
    settings = get_settings()
    try:
        household = ensure_seed_users(db, settings=settings)
        alex = authenticate_user(
            db,
            settings.seed_user_1_email,
            settings.seed_user_1_password,
        )
        sam = authenticate_user(
            db,
            settings.seed_user_2_email,
            settings.seed_user_2_password,
        )
        assert alex.household_id == household.id
        assert sam.household_id == household.id

        # idempotent
        again = ensure_seed_users(db, settings=settings)
        assert again.id == household.id
    finally:
        db.close()
