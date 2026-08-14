from app.services.units import CanonicalUnitValidation


class RecipeError(Exception):
    """Base recipe domain error."""


class RecipeNotFoundError(RecipeError):
    """Recipe does not exist in the given household."""


class RecipeForbiddenError(RecipeError):
    """Caller household does not own the recipe."""


class RecipeValidationError(RecipeError):
    """Invalid recipe or ingredient payload."""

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
