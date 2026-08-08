from datetime import timezone
import uuid

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.db.session import SessionLocal
from app.models import Household, User
from app.schemas import HouseholdRead, UserCreate, UserRead


def test_create_household_and_user_with_utc_timestamps() -> None:
    db = SessionLocal()
    try:
        household = Household(name="Test Home")
        db.add(household)
        db.flush()

        user = User(
            household_id=household.id,
            email=f"user-{uuid.uuid4()}@example.com",
            password_hash="hashed-password",
        )
        db.add(user)
        db.commit()
        db.refresh(household)
        db.refresh(user)

        assert household.id is not None
        assert user.household_id == household.id
        assert user.active is True
        assert household.created_at.tzinfo is not None
        assert user.created_at.tzinfo is not None
        assert household.created_at.utcoffset() == timezone.utc.utcoffset(None)
    finally:
        db.rollback()
        db.close()


def test_user_requires_existing_household() -> None:
    db = SessionLocal()
    try:
        user = User(
            household_id=uuid.uuid4(),
            email=f"orphan-{uuid.uuid4()}@example.com",
            password_hash="hashed-password",
        )
        db.add(user)
        with pytest.raises(IntegrityError):
            db.commit()
    finally:
        db.rollback()
        db.close()


def test_email_uniqueness_is_enforced() -> None:
    db = SessionLocal()
    email = f"dup-{uuid.uuid4()}@example.com"
    try:
        household = Household(name="Dup Home")
        db.add(household)
        db.flush()

        db.add(
            User(
                household_id=household.id,
                email=email,
                password_hash="hash-1",
            )
        )
        db.commit()

        db.add(
            User(
                household_id=household.id,
                email=email,
                password_hash="hash-2",
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
    finally:
        db.rollback()
        db.close()


def test_user_read_schema_excludes_password_hash() -> None:
    from datetime import datetime, timezone

    household_id = uuid.uuid4()
    household = Household(
        id=household_id,
        name="Schema Home",
        created_at=datetime.now(timezone.utc),
    )
    user = User(
        id=uuid.uuid4(),
        household_id=household_id,
        email="schema@example.com",
        password_hash="secret-hash",
        active=True,
        created_at=datetime.now(timezone.utc),
    )

    payload = UserRead.model_validate(user).model_dump()
    assert "password_hash" not in payload
    assert payload["email"] == "schema@example.com"

    household_payload = HouseholdRead.model_validate(household).model_dump()
    assert household_payload["name"] == "Schema Home"


def test_user_create_schema_validates_email_and_password() -> None:
    ok = UserCreate(email="valid@example.com", password="longenough")
    assert ok.email == "valid@example.com"

    with pytest.raises(ValidationError):
        UserCreate(email="not-an-email", password="longenough")

    with pytest.raises(ValidationError):
        UserCreate(email="valid@example.com", password="short")
