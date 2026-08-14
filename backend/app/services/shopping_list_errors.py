from app.services.units import CanonicalUnitValidation


class ShoppingListError(Exception):
    """Base shopping-list domain error."""


class ShoppingListNotFoundError(ShoppingListError):
    """Item does not exist in the given household."""


class ShoppingListForbiddenError(ShoppingListError):
    """Caller household does not own the item."""


class ShoppingListConflictError(ShoppingListError):
    """Duplicate food item/source row for this household."""


class ShoppingListValidationError(ShoppingListError):
    """Invalid shopping-list payload or source-type edit."""

    def __init__(
        self,
        message: str,
        *,
        field: str | None = None,
        code: str | None = None,
        validation: CanonicalUnitValidation | None = None,
    ) -> None:
        super().__init__(message)
        self.field = field
        self.code = code
        self.validation = validation

    def to_error_detail(self) -> dict[str, str] | str:
        if self.validation is not None and not self.validation.ok:
            return self.validation.to_error_detail()
        if self.field:
            return {
                "field": self.field,
                "message": str(self),
                "code": self.code or "invalid",
            }
        return str(self)
