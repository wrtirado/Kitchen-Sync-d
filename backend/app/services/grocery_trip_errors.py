from app.services.units import CanonicalUnitValidation


class GroceryTripError(Exception):
    """Base grocery-trip domain error."""


class GroceryTripNotFoundError(GroceryTripError):
    """Trip does not exist in the current household."""


class GroceryTripValidationError(GroceryTripError):
    """Invalid trip header or purchase line."""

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
