"""Domain/service layer for inventory-affecting operations and auth."""

from app.services.auth import (
    AuthError,
    AuthResult,
    InactiveUserError,
    InvalidCredentialsError,
    authenticate_user,
    create_user,
    ensure_seed_users,
    issue_access_token,
    login,
)
from app.services.categories import (
    CategoryConflictError,
    CategoryError,
    CategoryNotFoundError,
    create_category,
    get_category,
    get_category_or_raise,
    list_categories,
    update_category,
)

__all__ = [
    "AuthError",
    "AuthResult",
    "CategoryConflictError",
    "CategoryError",
    "CategoryNotFoundError",
    "InactiveUserError",
    "InvalidCredentialsError",
    "authenticate_user",
    "create_category",
    "create_user",
    "ensure_seed_users",
    "get_category",
    "get_category_or_raise",
    "issue_access_token",
    "list_categories",
    "login",
    "update_category",
]
