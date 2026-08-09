from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.models import User
from app.schemas.units import (
    CanonicalUnitValidationResult,
    UnitCatalogResponse,
    ValidateCanonicalUnitRequest,
    ValidateUnitCompatibilityRequest,
)
from app.services.units import (
    UnitFamily,
    list_units,
    validate_canonical_unit,
    validate_unit_compatibility,
)

router = APIRouter(prefix="/units", tags=["units"])


@router.get("", response_model=UnitCatalogResponse)
def get_unit_catalog(
    _current_user: User = Depends(get_current_user),
) -> UnitCatalogResponse:
    by_family = {
        family.value: list_units(family=family) for family in UnitFamily
    }
    return UnitCatalogResponse(
        units=list_units(),
        by_family=by_family,
    )


@router.post(
    "/validate-canonical",
    response_model=CanonicalUnitValidationResult,
)
def post_validate_canonical_unit(
    payload: ValidateCanonicalUnitRequest,
    _current_user: User = Depends(get_current_user),
) -> CanonicalUnitValidationResult:
    result = validate_canonical_unit(payload.unit)
    return CanonicalUnitValidationResult(
        ok=result.ok,
        field=result.field,
        reason=result.reason,
        code=result.code,
        unit=result.unit,
        family=result.family,
    )


@router.post(
    "/validate-compatibility",
    response_model=CanonicalUnitValidationResult,
)
def post_validate_unit_compatibility(
    payload: ValidateUnitCompatibilityRequest,
    _current_user: User = Depends(get_current_user),
) -> CanonicalUnitValidationResult:
    result = validate_unit_compatibility(payload.from_unit, payload.to_unit)
    return CanonicalUnitValidationResult(
        ok=result.ok,
        field=result.field,
        reason=result.reason,
        code=result.code,
        unit=result.unit,
        family=result.family,
    )
