from app.services.units import (
    UnitFamily,
    validate_canonical_unit,
    validate_unit_compatibility,
)


def test_validate_canonical_unit_accepts_supported_families() -> None:
    for unit, family in (
        ("lb", UnitFamily.WEIGHT),
        ("fl oz", UnitFamily.VOLUME),
        ("each", UnitFamily.COUNT),
    ):
        result = validate_canonical_unit(unit)
        assert result.ok is True
        assert result.field == "canonical_unit"
        assert result.reason is None
        assert result.family == family
        assert result.unit is not None


def test_validate_canonical_unit_rejects_unknown_and_blank() -> None:
    blank = validate_canonical_unit("  ")
    assert blank.ok is False
    assert blank.field == "canonical_unit"
    assert blank.code == "required"
    assert blank.reason

    unknown = validate_canonical_unit("bushel")
    assert unknown.ok is False
    assert unknown.code == "unknown_unit"
    assert "supported inventory unit" in (unknown.reason or "")
    detail = unknown.to_error_detail()
    assert detail["field"] == "canonical_unit"
    assert detail["message"] == unknown.reason
    assert detail["code"] == "unknown_unit"


def test_validate_unit_compatibility_blocks_density_and_count_mismatches() -> None:
    each_to_oz = validate_unit_compatibility("each", "oz")
    assert each_to_oz.ok is False
    assert each_to_oz.code == "count_family_mismatch"
    assert "each↔oz" in (each_to_oz.reason or "")

    cup_to_oz = validate_unit_compatibility("cup", "oz")
    assert cup_to_oz.ok is False
    assert cup_to_oz.code == "incompatible_family"
    assert "density" in (cup_to_oz.reason or "").lower()

    ok = validate_unit_compatibility("cup", "fl_oz")
    assert ok.ok is True
    assert ok.family == UnitFamily.VOLUME
