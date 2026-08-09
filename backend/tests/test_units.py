from decimal import Decimal

import pytest

from app.services.units import (
    CANONICAL_UNIT_CODES,
    FAMILY_BASE_UNIT,
    IncompatibleUnitError,
    UnitFamily,
    UnknownUnitError,
    assert_compatible,
    convert,
    convert_units,
    get_family,
    is_supported_unit,
    list_units,
    normalize_unit_code,
)


def test_catalog_covers_required_and_optional_units() -> None:
    required = {
        "oz",
        "lb",
        "g",
        "kg",
        "tsp",
        "tbsp",
        "cup",
        "fl_oz",
        "pint",
        "quart",
        "gallon",
        "ml",
        "l",
        "each",
    }
    assert required <= set(CANONICAL_UNIT_CODES)
    assert FAMILY_BASE_UNIT[UnitFamily.WEIGHT] == "g"
    assert FAMILY_BASE_UNIT[UnitFamily.VOLUME] == "ml"
    assert FAMILY_BASE_UNIT[UnitFamily.COUNT] == "each"


def test_normalize_aliases() -> None:
    assert normalize_unit_code("FL OZ") == "fl_oz"
    assert normalize_unit_code("lbs") == "lb"
    assert normalize_unit_code("Tablespoon") == "tbsp"
    assert normalize_unit_code("ea") == "each"


def test_get_family_and_supported_checks() -> None:
    assert get_family("lb") == UnitFamily.WEIGHT
    assert get_family("cup") == UnitFamily.VOLUME
    assert get_family("each") == UnitFamily.COUNT
    assert is_supported_unit("pint")
    assert not is_supported_unit("bushel")
    with pytest.raises(UnknownUnitError):
        get_family("stone")


def test_list_units_filters_by_family() -> None:
    assert "lb" in list_units(family=UnitFamily.WEIGHT)
    assert "cup" in list_units(family=UnitFamily.VOLUME)
    assert list_units(family=UnitFamily.COUNT) == ["each"]


@pytest.mark.parametrize(
    ("amount", "from_unit", "to_unit", "expected"),
    [
        (16, "oz", "lb", Decimal("1")),
        (1, "lb", "oz", Decimal("16")),
        (2, "cup", "fl_oz", Decimal("16")),
        (16, "fl_oz", "cup", Decimal("2")),
        (3, "tsp", "tbsp", Decimal("1")),
        (1, "tbsp", "tsp", Decimal("3")),
        (1, "gallon", "quart", Decimal("4")),
        (1, "quart", "pint", Decimal("2")),
        (1, "kg", "g", Decimal("1000")),
        (500, "ml", "l", Decimal("0.5")),
        (4, "each", "each", Decimal("4")),
    ],
)
def test_supported_conversions(
    amount: int,
    from_unit: str,
    to_unit: str,
    expected: Decimal,
) -> None:
    result = convert_units(amount, from_unit, to_unit)
    assert result == expected


def test_round_trip_weight_and_volume() -> None:
    lb = convert_units(Decimal("2.5"), "lb", "oz")
    back_lb = convert_units(lb, "oz", "lb")
    assert abs(back_lb - Decimal("2.5")) < Decimal("1e-12")

    cups = convert_units(Decimal("3"), "cup", "ml")
    back_cups = convert_units(cups, "ml", "cup")
    assert abs(back_cups - Decimal("3")) < Decimal("1e-12")


def test_reject_cross_family_and_unknown() -> None:
    with pytest.raises(IncompatibleUnitError):
        convert_units(1, "each", "oz")
    with pytest.raises(IncompatibleUnitError):
        convert_units(1, "cup", "lb")
    with pytest.raises(IncompatibleUnitError):
        convert_units(1, "oz", "fl_oz")
    with pytest.raises(UnknownUnitError):
        convert_units(1, "oz", "stone")


def test_assert_compatible_and_convert_result() -> None:
    source, target = assert_compatible("cup", "fl_oz")
    assert source.code == "cup"
    assert target.code == "fl_oz"

    result = convert(2, "cup", "fl oz")
    assert result.amount == Decimal("16")
    assert result.from_unit == "cup"
    assert result.to_unit == "fl_oz"
    assert result.family == UnitFamily.VOLUME


def test_all_same_family_pairs_convert() -> None:
    for family in (UnitFamily.WEIGHT, UnitFamily.VOLUME):
        units = list_units(family=family)
        for from_unit in units:
            for to_unit in units:
                value = convert_units(1, from_unit, to_unit)
                round_trip = convert_units(value, to_unit, from_unit)
                assert abs(round_trip - Decimal("1")) < Decimal("1e-9")
