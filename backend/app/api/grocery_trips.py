import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.grocery_trip import (
    GroceryTripCreate,
    GroceryTripListItem,
    GroceryTripListResponse,
    GroceryTripRead,
    normalize_trip_create,
)
from app.schemas.inventory import InventoryLocationRead, InventoryLotRead
from app.services.food_items import FoodItemNotFoundError
from app.services.grocery_trip_errors import (
    GroceryTripNotFoundError,
    GroceryTripValidationError,
)
from app.services.grocery_trip_queries import (
    get_grocery_trip_or_raise,
    list_grocery_trips,
    trip_totals,
)
from app.services.grocery_trips import record_grocery_trip
from app.services.inventory_errors import (
    InsufficientInventoryError,
    InventoryNotFoundError,
    InventoryValidationError,
)
from app.services.inventory_expiration import lot_expiration_fields


router = APIRouter(prefix="/grocery-trips", tags=["grocery-trips"])


def _http_for_trip_error(exc: Exception) -> HTTPException:
    if isinstance(exc, (GroceryTripNotFoundError, FoodItemNotFoundError)):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, InventoryNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, InsufficientInventoryError):
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    if isinstance(exc, GroceryTripValidationError):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.to_error_detail(),
        )
    if isinstance(exc, InventoryValidationError):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.to_error_detail(),
        )
    raise exc


def _lot_read(lot) -> InventoryLotRead:
    extra = lot_expiration_fields(lot)
    location = None
    if lot.storage_location is not None:
        location = InventoryLocationRead.model_validate(lot.storage_location)
    return InventoryLotRead.model_validate(lot).model_copy(
        update={
            "expiration_status": extra["expiration_status"],
            "days_until_expiration": extra["days_until_expiration"],
            "storage_location": location,
        }
    )


def _trip_read(trip) -> GroceryTripRead:
    line_count, total_cost = trip_totals(trip)
    return GroceryTripRead(
        id=trip.id,
        household_id=trip.household_id,
        store=trip.store,
        purchase_date=trip.purchase_date,
        notes=trip.notes,
        created_by=trip.created_by,
        created_at=trip.created_at,
        line_count=line_count,
        total_cost=total_cost,
        lots=[_lot_read(lot) for lot in trip.lots],
    )


def _trip_list_item(trip) -> GroceryTripListItem:
    line_count, total_cost = trip_totals(trip)
    return GroceryTripListItem(
        id=trip.id,
        household_id=trip.household_id,
        store=trip.store,
        purchase_date=trip.purchase_date,
        notes=trip.notes,
        created_by=trip.created_by,
        created_at=trip.created_at,
        line_count=line_count,
        total_cost=total_cost,
    )


@router.get("", response_model=GroceryTripListResponse)
def get_grocery_trips(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GroceryTripListResponse:
    trips = list_grocery_trips(db, current_user.household_id)
    return GroceryTripListResponse(items=[_trip_list_item(trip) for trip in trips])


@router.post(
    "",
    response_model=GroceryTripRead,
    status_code=status.HTTP_201_CREATED,
)
def post_grocery_trip(
    payload: GroceryTripCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GroceryTripRead:
    try:
        command = normalize_trip_create(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"field": "purchase_lines", "message": str(exc), "code": "invalid"},
        ) from exc
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exc.errors(),
        ) from exc

    try:
        trip = record_grocery_trip(
            db,
            current_user.household_id,
            current_user.id,
            command,
        )
    except (
        GroceryTripValidationError,
        GroceryTripNotFoundError,
        FoodItemNotFoundError,
        InventoryValidationError,
        InventoryNotFoundError,
    ) as exc:
        raise _http_for_trip_error(exc) from exc

    trip = get_grocery_trip_or_raise(db, current_user.household_id, trip.id)
    return _trip_read(trip)


@router.get("/{trip_id}", response_model=GroceryTripRead)
def get_grocery_trip_detail(
    trip_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GroceryTripRead:
    try:
        trip = get_grocery_trip_or_raise(db, current_user.household_id, trip_id)
    except GroceryTripNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return _trip_read(trip)
