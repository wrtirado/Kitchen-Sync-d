"""Unit catalog and family-compatible conversion service.

Conversions are allowed only within a measurement family:
- weight: oz, lb (+ g, kg)
- volume: tsp, tbsp, cup, fl_oz, pint, quart, gallon (+ ml, l)
- count: each → each only

No density / cross-family conversions.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Final


class UnitFamily(StrEnum):
    WEIGHT = "weight"
    VOLUME = "volume"
    COUNT = "count"


class UnitError(Exception):
    """Base unit-conversion error."""


class UnknownUnitError(UnitError):
    """Unit code is not in the catalog."""


class IncompatibleUnitError(UnitError):
    """Units belong to different families or violate count rules."""


@dataclass(frozen=True, slots=True)
class UnitDefinition:
    code: str
    family: UnitFamily
    # Amount of the family base unit represented by 1 of this unit.
    to_base: Decimal
    aliases: tuple[str, ...] = ()


# Internal bases: grams (weight), milliliters (volume), each (count).
_OZ_TO_G = Decimal("28.349523125")
_LB_TO_G = Decimal("453.59237")  # exactly 16 oz
_FL_OZ_TO_ML = Decimal("29.5735295625")

UNIT_CATALOG: Final[dict[str, UnitDefinition]] = {}


def _register(definition: UnitDefinition) -> None:
    UNIT_CATALOG[definition.code] = definition
    for alias in definition.aliases:
        UNIT_CATALOG[alias] = definition


# Weight (base: gram)
_register(
    UnitDefinition(
        code="g",
        family=UnitFamily.WEIGHT,
        to_base=Decimal("1"),
        aliases=("gram", "grams"),
    )
)
_register(
    UnitDefinition(
        code="kg",
        family=UnitFamily.WEIGHT,
        to_base=Decimal("1000"),
        aliases=("kilogram", "kilograms"),
    )
)
_register(
    UnitDefinition(
        code="oz",
        family=UnitFamily.WEIGHT,
        to_base=_OZ_TO_G,
        aliases=("ounce", "ounces"),
    )
)
_register(
    UnitDefinition(
        code="lb",
        family=UnitFamily.WEIGHT,
        to_base=_LB_TO_G,
        aliases=("lbs", "pound", "pounds"),
    )
)

# Volume (base: milliliter). US customary ratios stay exact via fl_oz.
_register(
    UnitDefinition(
        code="ml",
        family=UnitFamily.VOLUME,
        to_base=Decimal("1"),
        aliases=("milliliter", "milliliters", "millilitre", "millilitres"),
    )
)
_register(
    UnitDefinition(
        code="l",
        family=UnitFamily.VOLUME,
        to_base=Decimal("1000"),
        aliases=("liter", "liters", "litre", "litres"),
    )
)
_register(
    UnitDefinition(
        code="fl_oz",
        family=UnitFamily.VOLUME,
        to_base=_FL_OZ_TO_ML,
        aliases=("floz", "fl oz", "fluid_oz", "fluid ounce", "fluid ounces"),
    )
)
_register(
    UnitDefinition(
        code="tsp",
        family=UnitFamily.VOLUME,
        to_base=_FL_OZ_TO_ML / Decimal("6"),
        aliases=("teaspoon", "teaspoons"),
    )
)
_register(
    UnitDefinition(
        code="tbsp",
        family=UnitFamily.VOLUME,
        to_base=_FL_OZ_TO_ML / Decimal("2"),
        aliases=("tablespoon", "tablespoons"),
    )
)
_register(
    UnitDefinition(
        code="cup",
        family=UnitFamily.VOLUME,
        to_base=_FL_OZ_TO_ML * Decimal("8"),
        aliases=("cups",),
    )
)
_register(
    UnitDefinition(
        code="pint",
        family=UnitFamily.VOLUME,
        to_base=_FL_OZ_TO_ML * Decimal("16"),
        aliases=("pt", "pints"),
    )
)
_register(
    UnitDefinition(
        code="quart",
        family=UnitFamily.VOLUME,
        to_base=_FL_OZ_TO_ML * Decimal("32"),
        aliases=("qt", "quarts"),
    )
)
_register(
    UnitDefinition(
        code="gallon",
        family=UnitFamily.VOLUME,
        to_base=_FL_OZ_TO_ML * Decimal("128"),
        aliases=("gal", "gallons"),
    )
)

# Count (base: each)
_register(
    UnitDefinition(
        code="each",
        family=UnitFamily.COUNT,
        to_base=Decimal("1"),
        aliases=("ea", "count", "unit", "units"),
    )
)

CANONICAL_UNIT_CODES: Final[tuple[str, ...]] = tuple(
    sorted({definition.code for definition in UNIT_CATALOG.values()})
)

FAMILY_BASE_UNIT: Final[dict[UnitFamily, str]] = {
    UnitFamily.WEIGHT: "g",
    UnitFamily.VOLUME: "ml",
    UnitFamily.COUNT: "each",
}


def normalize_unit_code(unit: str) -> str:
    raw = unit.strip().lower()
    spaced = " ".join(raw.split())
    candidates = (
        spaced,
        spaced.replace(" ", "_").replace("-", "_"),
        spaced.replace("-", "_"),
    )
    for candidate in candidates:
        if candidate in UNIT_CATALOG:
            return UNIT_CATALOG[candidate].code
    raise UnknownUnitError(f"Unknown unit: {unit!r}")


def get_unit(unit: str) -> UnitDefinition:
    code = normalize_unit_code(unit)
    return UNIT_CATALOG[code]


def get_family(unit: str) -> UnitFamily:
    return get_unit(unit).family


def is_supported_unit(unit: str) -> bool:
    try:
        normalize_unit_code(unit)
        return True
    except UnknownUnitError:
        return False


def compatible_units(canonical_unit: str) -> list[str]:
    """Units that can convert to the given canonical unit (same family)."""
    definition = get_unit(canonical_unit)
    return list_units(family=definition.family)


def list_units(*, family: UnitFamily | None = None) -> list[str]:
    codes = sorted({definition.code for definition in UNIT_CATALOG.values()})
    if family is None:
        return codes
    return [
        code
        for code in codes
        if UNIT_CATALOG[code].family == family
    ]


def assert_compatible(from_unit: str, to_unit: str) -> tuple[UnitDefinition, UnitDefinition]:
    source = get_unit(from_unit)
    target = get_unit(to_unit)
    if source.family != target.family:
        raise IncompatibleUnitError(
            f"Cannot convert between {source.family} ({source.code}) "
            f"and {target.family} ({target.code})"
        )
    if source.family == UnitFamily.COUNT and source.code != target.code:
        raise IncompatibleUnitError(
            "Count units only convert each → each"
        )
    return source, target


def convert_via_base_unit(
    amount: Decimal | int | float | str,
    from_unit: str,
    to_unit: str,
) -> Decimal:
    source, target = assert_compatible(from_unit, to_unit)
    try:
        value = amount if isinstance(amount, Decimal) else Decimal(str(amount))
    except (InvalidOperation, ValueError) as exc:
        raise UnitError(f"Invalid amount: {amount!r}") from exc

    if source.code == target.code:
        return value

    base_amount = value * source.to_base
    return base_amount / target.to_base


def convert_units(
    amount: Decimal | int | float | str,
    from_unit: str,
    to_unit: str,
) -> Decimal:
    """Public conversion API used by inventory/recipe features."""
    return convert_via_base_unit(amount, from_unit, to_unit)


@dataclass(frozen=True, slots=True)
class ConversionResult:
    amount: Decimal
    from_unit: str
    to_unit: str
    family: UnitFamily


def convert(
    amount: Decimal | int | float | str,
    from_unit: str,
    to_unit: str,
) -> ConversionResult:
    source, target = assert_compatible(from_unit, to_unit)
    converted = convert_via_base_unit(amount, source.code, target.code)
    return ConversionResult(
        amount=converted,
        from_unit=source.code,
        to_unit=target.code,
        family=source.family,
    )


CANONICAL_UNIT_FIELD: Final[str] = "canonical_unit"


@dataclass(frozen=True, slots=True)
class CanonicalUnitValidation:
    """Stable contract for food-item create/edit unit feedback."""

    ok: bool
    field: str = CANONICAL_UNIT_FIELD
    reason: str | None = None
    code: str | None = None
    unit: str | None = None
    family: UnitFamily | None = None

    def to_error_detail(self) -> dict[str, str]:
        return {
            "field": self.field,
            "message": self.reason or "Invalid canonical unit",
            "code": self.code or "invalid_unit",
        }


def validate_canonical_unit(unit: str | None) -> CanonicalUnitValidation:
    """Validate a food item's canonical inventory unit for form feedback."""
    if unit is None or not str(unit).strip():
        return CanonicalUnitValidation(
            ok=False,
            reason="Choose a canonical unit for this food item.",
            code="required",
        )

    try:
        definition = get_unit(unit)
    except UnknownUnitError:
        return CanonicalUnitValidation(
            ok=False,
            reason=(
                f"{unit!r} is not a supported inventory unit. "
                "Use a weight (oz, lb), volume (cup, fl_oz), or count (each) unit."
            ),
            code="unknown_unit",
        )

    return CanonicalUnitValidation(
        ok=True,
        unit=definition.code,
        family=definition.family,
    )


def validate_unit_compatibility(
    from_unit: str,
    to_unit: str,
) -> CanonicalUnitValidation:
    """Explain whether two units can convert (no density / cross-family)."""
    try:
        source = get_unit(from_unit)
    except UnknownUnitError:
        return CanonicalUnitValidation(
            ok=False,
            reason=f"{from_unit!r} is not a supported inventory unit.",
            code="unknown_unit",
        )
    try:
        target = get_unit(to_unit)
    except UnknownUnitError:
        return CanonicalUnitValidation(
            ok=False,
            reason=f"{to_unit!r} is not a supported inventory unit.",
            code="unknown_unit",
        )

    if source.family != target.family:
        if UnitFamily.COUNT in (source.family, target.family):
            reason = (
                "Cannot convert between count (each) and "
                f"{source.family if source.family != UnitFamily.COUNT else target.family}. "
                "Density-style conversions like each↔oz are not supported."
            )
            code = "count_family_mismatch"
        else:
            reason = (
                f"Cannot convert {source.family} ({source.code}) to "
                f"{target.family} ({target.code}). "
                "Only same-family conversions are allowed — "
                "density conversions (e.g. cup↔oz) are not supported."
            )
            code = "incompatible_family"
        return CanonicalUnitValidation(
            ok=False,
            reason=reason,
            code=code,
            unit=source.code,
            family=source.family,
        )

    if source.family == UnitFamily.COUNT and source.code != target.code:
        return CanonicalUnitValidation(
            ok=False,
            reason="Count units only convert each → each.",
            code="count_mismatch",
            unit=source.code,
            family=source.family,
        )

    return CanonicalUnitValidation(
        ok=True,
        unit=source.code,
        family=source.family,
    )
