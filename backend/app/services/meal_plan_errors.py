from app.services.units import CanonicalUnitValidation


class MealPlanError(Exception):
    """Base meal-plan domain error."""


class MealPlanNotFoundError(MealPlanError):
    """Instance does not exist in the given household."""


class MealPlanForbiddenError(MealPlanError):
    """Caller household does not own the instance."""


class MealPlanValidationError(MealPlanError):
    """Invalid meal-plan payload or lifecycle mutation."""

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
