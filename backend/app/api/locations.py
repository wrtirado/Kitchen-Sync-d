import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.location import (
    StorageLocationCreate,
    StorageLocationRead,
    StorageLocationTreeNode,
    StorageLocationUpdate,
)
from app.services.locations import (
    LocationInUseError,
    LocationNotFoundError,
    LocationValidationError,
    create_location,
    delete_location,
    get_location_or_raise,
    get_location_tree,
    update_location,
)

router = APIRouter(prefix="/locations", tags=["locations"])


@router.get("", response_model=list[StorageLocationTreeNode])
def get_locations(
    include_inactive: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StorageLocationTreeNode]:
    return get_location_tree(
        db,
        current_user.household_id,
        include_inactive=include_inactive,
    )


@router.post(
    "",
    response_model=StorageLocationRead,
    status_code=status.HTTP_201_CREATED,
)
def post_location(
    payload: StorageLocationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StorageLocationRead:
    try:
        location = create_location(
            db,
            current_user.household_id,
            name=payload.name,
            parent_location_id=payload.parent_location_id,
            sort_order=payload.sort_order,
            active=payload.active,
        )
    except LocationValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except LocationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return StorageLocationRead.model_validate(location)


@router.get("/{location_id}", response_model=StorageLocationRead)
def get_location_by_id(
    location_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StorageLocationRead:
    try:
        location = get_location_or_raise(
            db,
            current_user.household_id,
            location_id,
        )
    except LocationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return StorageLocationRead.model_validate(location)


@router.patch("/{location_id}", response_model=StorageLocationRead)
def patch_location(
    location_id: uuid.UUID,
    payload: StorageLocationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StorageLocationRead:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided to update",
        )

    try:
        location = update_location(
            db,
            current_user.household_id,
            location_id,
            name=updates.get("name"),
            parent_location_id=updates.get("parent_location_id"),
            set_parent="parent_location_id" in updates,
            sort_order=updates.get("sort_order"),
            active=updates.get("active"),
        )
    except LocationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except LocationValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    return StorageLocationRead.model_validate(location)


@router.delete("/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_location_by_id(
    location_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    try:
        delete_location(db, current_user.household_id, location_id)
    except LocationNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except LocationInUseError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
