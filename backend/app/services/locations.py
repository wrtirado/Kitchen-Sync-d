from datetime import datetime, timezone
import uuid

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models import InventoryLot, StorageLocation
from app.schemas.location import StorageLocationTreeNode
from app.services.seed_data import STARTER_LOCATION_TREE


class LocationError(Exception):
    """Base storage-location domain error."""


class LocationNotFoundError(LocationError):
    """Location does not exist in the given household."""


class LocationValidationError(LocationError):
    """Invalid parent, cycle, or location payload."""


class LocationInUseError(LocationError):
    """Location cannot be deleted because children or inventory lots reference it."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _base_query(household_id: uuid.UUID) -> Select[tuple[StorageLocation]]:
    return select(StorageLocation).where(
        StorageLocation.household_id == household_id
    )


def list_locations(
    db: Session,
    household_id: uuid.UUID,
    *,
    include_inactive: bool = False,
) -> list[StorageLocation]:
    statement = _base_query(household_id)
    if not include_inactive:
        statement = statement.where(StorageLocation.active.is_(True))
    statement = statement.order_by(
        StorageLocation.sort_order.asc(),
        StorageLocation.name.asc(),
    )
    return list(db.scalars(statement).all())


def get_location(
    db: Session,
    household_id: uuid.UUID,
    location_id: uuid.UUID,
) -> StorageLocation | None:
    statement = _base_query(household_id).where(StorageLocation.id == location_id)
    return db.scalars(statement).first()


def get_location_or_raise(
    db: Session,
    household_id: uuid.UUID,
    location_id: uuid.UUID,
) -> StorageLocation:
    location = get_location(db, household_id, location_id)
    if location is None:
        raise LocationNotFoundError("Location not found")
    return location


def _next_sort_order(
    db: Session,
    household_id: uuid.UUID,
    parent_location_id: uuid.UUID | None,
) -> int:
    statement = select(func.max(StorageLocation.sort_order)).where(
        StorageLocation.household_id == household_id
    )
    if parent_location_id is None:
        statement = statement.where(StorageLocation.parent_location_id.is_(None))
    else:
        statement = statement.where(
            StorageLocation.parent_location_id == parent_location_id
        )
    current_max = db.scalar(statement)
    return 0 if current_max is None else int(current_max) + 1


def assert_same_household_parent(
    db: Session,
    household_id: uuid.UUID,
    parent_location_id: uuid.UUID | None,
) -> StorageLocation | None:
    if parent_location_id is None:
        return None
    parent = get_location(db, household_id, parent_location_id)
    if parent is None:
        raise LocationValidationError(
            "Parent location must belong to the same household"
        )
    return parent


def _descendant_ids(
    db: Session,
    household_id: uuid.UUID,
    root_id: uuid.UUID,
) -> set[uuid.UUID]:
    """Collect all descendant ids under root (not including root)."""
    locations = list_locations(db, household_id, include_inactive=True)
    children_by_parent: dict[uuid.UUID | None, list[StorageLocation]] = {}
    for location in locations:
        children_by_parent.setdefault(location.parent_location_id, []).append(
            location
        )

    found: set[uuid.UUID] = set()
    stack = [root_id]
    while stack:
        current = stack.pop()
        for child in children_by_parent.get(current, []):
            if child.id not in found:
                found.add(child.id)
                stack.append(child.id)
    return found


def assert_no_cycle(
    db: Session,
    household_id: uuid.UUID,
    location_id: uuid.UUID,
    parent_location_id: uuid.UUID | None,
) -> None:
    if parent_location_id is None:
        return
    if parent_location_id == location_id:
        raise LocationValidationError("A location cannot be its own parent")
    descendants = _descendant_ids(db, household_id, location_id)
    if parent_location_id in descendants:
        raise LocationValidationError(
            "Cannot move a location under one of its descendants"
        )


def build_location_tree(
    locations: list[StorageLocation],
) -> list[StorageLocationTreeNode]:
    nodes: dict[uuid.UUID, StorageLocationTreeNode] = {}
    for location in locations:
        nodes[location.id] = StorageLocationTreeNode(
            id=location.id,
            household_id=location.household_id,
            parent_location_id=location.parent_location_id,
            name=location.name,
            sort_order=location.sort_order,
            active=location.active,
            created_at=location.created_at,
            updated_at=location.updated_at,
            children=[],
        )

    roots: list[StorageLocationTreeNode] = []
    for location in locations:
        node = nodes[location.id]
        parent_id = location.parent_location_id
        if parent_id is not None and parent_id in nodes:
            nodes[parent_id].children.append(node)
        else:
            roots.append(node)

    def sort_recursive(items: list[StorageLocationTreeNode]) -> None:
        items.sort(key=lambda item: (item.sort_order, item.name))
        for item in items:
            sort_recursive(item.children)

    sort_recursive(roots)
    return roots


def get_location_tree(
    db: Session,
    household_id: uuid.UUID,
    *,
    include_inactive: bool = False,
) -> list[StorageLocationTreeNode]:
    return build_location_tree(
        list_locations(db, household_id, include_inactive=include_inactive)
    )


def create_location(
    db: Session,
    household_id: uuid.UUID,
    *,
    name: str,
    parent_location_id: uuid.UUID | None = None,
    sort_order: int | None = None,
    active: bool = True,
    commit: bool = True,
) -> StorageLocation:
    cleaned_name = name.strip()
    if not cleaned_name:
        raise LocationValidationError("Location name is required")

    assert_same_household_parent(db, household_id, parent_location_id)

    location = StorageLocation(
        household_id=household_id,
        name=cleaned_name,
        parent_location_id=parent_location_id,
        sort_order=(
            sort_order
            if sort_order is not None
            else _next_sort_order(db, household_id, parent_location_id)
        ),
        active=active,
    )
    db.add(location)
    if commit:
        db.commit()
        db.refresh(location)
    else:
        db.flush()
    return location


def update_location(
    db: Session,
    household_id: uuid.UUID,
    location_id: uuid.UUID,
    *,
    name: str | None = None,
    parent_location_id: uuid.UUID | None = None,
    set_parent: bool = False,
    sort_order: int | None = None,
    active: bool | None = None,
) -> StorageLocation:
    location = get_location_or_raise(db, household_id, location_id)

    if name is not None:
        cleaned_name = name.strip()
        if not cleaned_name:
            raise LocationValidationError("Location name is required")
        location.name = cleaned_name

    if set_parent:
        assert_same_household_parent(db, household_id, parent_location_id)
        assert_no_cycle(db, household_id, location_id, parent_location_id)
        location.parent_location_id = parent_location_id

    if sort_order is not None:
        location.sort_order = sort_order
    if active is not None:
        location.active = active

    location.updated_at = _utcnow()
    db.commit()
    db.refresh(location)
    return location


def delete_location(
    db: Session,
    household_id: uuid.UUID,
    location_id: uuid.UUID,
) -> None:
    location = get_location_or_raise(db, household_id, location_id)

    child_count = db.scalar(
        select(func.count())
        .select_from(StorageLocation)
        .where(StorageLocation.parent_location_id == location.id)
    )
    if child_count:
        raise LocationInUseError(
            "Cannot delete a location that still has child locations. "
            "Move or delete the children first."
        )

    lot_count = db.scalar(
        select(func.count())
        .select_from(InventoryLot)
        .where(InventoryLot.storage_location_id == location.id)
    )
    if lot_count:
        raise LocationInUseError(
            "Cannot delete a location that is referenced by inventory lots. "
            "Deactivate it instead."
        )

    db.delete(location)
    db.commit()


def _find_by_name_and_parent(
    db: Session,
    household_id: uuid.UUID,
    name: str,
    parent_location_id: uuid.UUID | None,
) -> StorageLocation | None:
    statement = _base_query(household_id).where(StorageLocation.name == name)
    if parent_location_id is None:
        statement = statement.where(StorageLocation.parent_location_id.is_(None))
    else:
        statement = statement.where(
            StorageLocation.parent_location_id == parent_location_id
        )
    return db.scalars(statement).first()


def _seed_node(
    db: Session,
    household_id: uuid.UUID,
    node: dict,
    parent_location_id: uuid.UUID | None,
) -> StorageLocation:
    existing = _find_by_name_and_parent(
        db,
        household_id,
        node["name"],
        parent_location_id,
    )
    if existing is not None:
        location = existing
    else:
        location = create_location(
            db,
            household_id,
            name=node["name"],
            parent_location_id=parent_location_id,
            sort_order=node.get("sort_order"),
            commit=False,
        )

    for child in node.get("children", []):
        _seed_node(db, household_id, child, location.id)
    return location


def seed_starter_locations(
    db: Session,
    household_id: uuid.UUID,
    *,
    commit: bool = True,
) -> list[StorageLocation]:
    """Idempotently create the editable starter location tree for a household."""
    for root in STARTER_LOCATION_TREE:
        _seed_node(db, household_id, root, None)
    if commit:
        db.commit()
    else:
        db.flush()
    return list_locations(db, household_id, include_inactive=True)
