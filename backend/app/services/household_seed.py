"""Per-household starter seed service for categories and storage locations."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import FoodCategory, Household, StorageLocation
from app.services.categories import (
    create_category,
    get_category_by_name,
    list_categories,
)
from app.services.locations import list_locations, seed_starter_locations
from app.services.seed_data import (
    EXPECTED_STARTER_LOCATION_COUNT,
    STARTER_CATEGORIES,
    STARTER_CATEGORY_NAMES,
)


@dataclass(frozen=True)
class HouseholdSeedResult:
    household_id: uuid.UUID
    categories: list[FoodCategory]
    locations: list[StorageLocation]


def seed_starter_categories(
    db: Session,
    household_id: uuid.UUID,
    *,
    commit: bool = True,
) -> list[FoodCategory]:
    """Idempotently create starter food categories for a household."""
    for item in STARTER_CATEGORIES:
        existing = get_category_by_name(db, household_id, item["name"])
        if existing is None:
            create_category(
                db,
                household_id,
                name=item["name"],
                sort_order=item["sort_order"],
                commit=False,
            )
    if commit:
        db.commit()
    else:
        db.flush()
    return list_categories(db, household_id, include_inactive=True)


def seed_household_catalog(
    db: Session,
    household_id: uuid.UUID,
    *,
    commit: bool = True,
) -> HouseholdSeedResult:
    """Seed starter categories + locations for a household (idempotent)."""
    categories = seed_starter_categories(db, household_id, commit=False)
    locations = seed_starter_locations(db, household_id, commit=False)
    if commit:
        db.commit()
        for category in categories:
            db.refresh(category)
        for location in locations:
            db.refresh(location)
    else:
        db.flush()
    return HouseholdSeedResult(
        household_id=household_id,
        categories=categories,
        locations=locations,
    )


def create_household(
    db: Session,
    name: str,
    *,
    seed_catalog: bool = True,
) -> Household:
    """Create a household and optionally populate starter catalog data."""
    cleaned = name.strip()
    if not cleaned:
        raise ValueError("Household name is required")

    household = Household(name=cleaned)
    db.add(household)
    db.flush()

    if seed_catalog:
        seed_household_catalog(db, household.id, commit=False)

    db.commit()
    db.refresh(household)
    return household


def assert_starter_catalog_shape(result: HouseholdSeedResult) -> None:
    """Helper for tests: starter seed contains the expected catalog shape."""
    names = [category.name for category in result.categories]
    assert names == STARTER_CATEGORY_NAMES
    assert len(result.locations) == EXPECTED_STARTER_LOCATION_COUNT
