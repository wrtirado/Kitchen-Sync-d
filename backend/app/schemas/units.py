from pydantic import BaseModel, ConfigDict, Field

from app.services.units import UnitFamily


class CanonicalUnitValidationResult(BaseModel):
    """API/UI contract for canonical unit validation feedback."""

    model_config = ConfigDict(from_attributes=True)

    ok: bool
    field: str = "canonical_unit"
    reason: str | None = None
    code: str | None = None
    unit: str | None = None
    family: UnitFamily | None = None


class FieldErrorDetail(BaseModel):
    field: str
    message: str
    code: str


class ValidateCanonicalUnitRequest(BaseModel):
    unit: str | None = Field(default=None, max_length=32)


class ValidateUnitCompatibilityRequest(BaseModel):
    from_unit: str = Field(min_length=1, max_length=32)
    to_unit: str = Field(min_length=1, max_length=32)


class UnitCatalogResponse(BaseModel):
    units: list[str]
    by_family: dict[str, list[str]]
