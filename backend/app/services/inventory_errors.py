from decimal import Decimal

from app.services.messages import insufficient_available
from app.services.units import CanonicalUnitValidation


class InventoryError(Exception):
    """Base inventory domain error."""


class InventoryNotFoundError(InventoryError):
    """Food item or lot is not in the household."""


class InventoryValidationError(InventoryError):
    """Invalid quantity, unit, location, or payload."""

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


class InsufficientInventoryError(InventoryError):
    """Requested consumption exceeds available actual quantity."""

    def __init__(
        self,
        shortfall: Decimal,
        *,
        deficiencies: list[dict] | None = None,
    ) -> None:
        self.shortfall = shortfall
        self.deficiencies = deficiencies or []
        super().__init__(insufficient_available(shortfall))


InsufficientActual = InsufficientInventoryError
