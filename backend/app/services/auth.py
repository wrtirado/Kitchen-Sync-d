from dataclasses import dataclass
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models import Household, User


class AuthError(Exception):
    """Base authentication error."""


class InvalidCredentialsError(AuthError):
    """Email/password combination is invalid."""


class InactiveUserError(AuthError):
    """Authenticated identity exists but is inactive."""


@dataclass(frozen=True)
class AuthResult:
    user: User
    access_token: str
    token_type: str = "bearer"


def get_user_by_email(db: Session, email: str) -> User | None:
    statement = select(User).where(User.email == email.lower())
    return db.scalars(statement).first()


def get_user_by_id(db: Session, user_id: uuid.UUID) -> User | None:
    statement = (
        select(User)
        .options(joinedload(User.household))
        .where(User.id == user_id)
    )
    return db.scalars(statement).first()


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = get_user_by_email(db, email.strip().lower())
    if user is None or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError("Invalid email or password")
    if not user.active:
        raise InactiveUserError("User account is inactive")
    return user


def issue_access_token(user: User) -> str:
    return create_access_token(user_id=user.id, household_id=user.household_id)


def login(db: Session, email: str, password: str) -> AuthResult:
    user = authenticate_user(db, email, password)
    token = issue_access_token(user)
    return AuthResult(user=user, access_token=token)


def create_user(
    db: Session,
    *,
    household_id: uuid.UUID,
    email: str,
    password: str,
    active: bool = True,
) -> User:
    user = User(
        household_id=household_id,
        email=email.strip().lower(),
        password_hash=hash_password(password),
        active=active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def ensure_seed_users(
    db: Session,
    settings: Settings | None = None,
) -> Household:
    """Create the default household and two seed users if missing."""
    from app.services.household_seed import seed_household_catalog

    settings = settings or get_settings()

    existing_seed = get_user_by_email(db, settings.seed_user_1_email)
    seed_catalog = existing_seed is None
    if existing_seed is not None:
        household = db.get(Household, existing_seed.household_id)
        if household is None:
            raise RuntimeError("Seed user exists without household")
    else:
        household = db.scalars(
            select(Household).where(Household.name == settings.household_name)
        ).first()
        if household is None:
            household = Household(name=settings.household_name)
            db.add(household)
            db.flush()

    for email, password in (
        (settings.seed_user_1_email, settings.seed_user_1_password),
        (settings.seed_user_2_email, settings.seed_user_2_password),
    ):
        existing = get_user_by_email(db, email)
        if existing is None:
            db.add(
                User(
                    household_id=household.id,
                    email=email.strip().lower(),
                    password_hash=hash_password(password),
                    active=True,
                )
            )

    # Seed catalog only on first household create so deleted starter
    # locations/categories are not resurrected on API restart.
    if seed_catalog:
        seed_household_catalog(db, household.id, commit=False)
    db.commit()
    db.refresh(household)
    return household
