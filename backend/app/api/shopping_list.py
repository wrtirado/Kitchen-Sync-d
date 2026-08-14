import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.models.shopping_list import ShoppingListItem
from app.schemas.shopping_list import (
    ShoppingListItemRead,
    ShoppingListItemUpdate,
    ShoppingListManualCreate,
    ShoppingListPrefillTripItem,
    ShoppingListPrefillTripResponse,
    ShoppingListResponse,
)
from app.services.food_items import FoodItemNotFoundError
from app.services.shopping_list import (
    create_manual_item,
    delete_shopping_item,
    get_shopping_item_or_raise,
    list_shopping_items,
    prefill_trip_items,
    update_shopping_item,
)
from app.services.shopping_list_errors import (
    ShoppingListConflictError,
    ShoppingListForbiddenError,
    ShoppingListNotFoundError,
    ShoppingListValidationError,
)


router = APIRouter(prefix="/shopping-list", tags=["shopping-list"])


def _http_for_shopping_error(exc: Exception) -> HTTPException:
    if isinstance(exc, (ShoppingListNotFoundError, FoodItemNotFoundError)):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, ShoppingListForbiddenError):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    if isinstance(exc, ShoppingListConflictError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, ShoppingListValidationError):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.to_error_detail(),
        )
    raise exc


def _item_read(item: ShoppingListItem) -> ShoppingListItemRead:
    name = item.food_item.name if item.food_item is not None else ""
    return ShoppingListItemRead(
        id=item.id,
        household_id=item.household_id,
        food_item_id=item.food_item_id,
        food_item_name=name,
        source_type=item.source_type,
        required_quantity=item.required_quantity,
        unit=item.unit,
        manual_quantity=item.manual_quantity,
        checked=item.checked,
        notes=item.notes,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


@router.get("", response_model=ShoppingListResponse)
def get_shopping_list(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ShoppingListResponse:
    items = list_shopping_items(db, current_user.household_id)
    return ShoppingListResponse(items=[_item_read(item) for item in items])


@router.get("/prefill-trip", response_model=ShoppingListPrefillTripResponse)
def get_shopping_list_prefill_trip(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ShoppingListPrefillTripResponse:
    items = prefill_trip_items(db, current_user.household_id)
    return ShoppingListPrefillTripResponse(
        items=[
            ShoppingListPrefillTripItem(
                food_item_id=item.food_item_id,
                food_item_name=item.food_item.name if item.food_item is not None else "",
                planned_qty=item.required_quantity,
                unit=item.unit,
                checked=item.checked,
                notes=item.notes,
            )
            for item in items
        ]
    )


@router.post(
    "/manual-items",
    response_model=ShoppingListItemRead,
    status_code=status.HTTP_201_CREATED,
)
def post_manual_shopping_item(
    payload: ShoppingListManualCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ShoppingListItemRead:
    try:
        item = create_manual_item(db, current_user.household_id, payload)
    except (
        ShoppingListConflictError,
        ShoppingListValidationError,
        FoodItemNotFoundError,
    ) as exc:
        raise _http_for_shopping_error(exc) from exc
    return _item_read(item)


@router.patch("/items/{item_id}", response_model=ShoppingListItemRead)
def patch_shopping_item(
    item_id: uuid.UUID,
    payload: ShoppingListItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ShoppingListItemRead:
    try:
        get_shopping_item_or_raise(db, current_user.household_id, item_id)
        item = update_shopping_item(db, current_user.household_id, item_id, payload)
    except (
        ShoppingListNotFoundError,
        ShoppingListForbiddenError,
        ShoppingListValidationError,
        FoodItemNotFoundError,
    ) as exc:
        raise _http_for_shopping_error(exc) from exc
    return _item_read(item)


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_manual_shopping_item(
    item_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    try:
        delete_shopping_item(db, current_user.household_id, item_id)
    except (
        ShoppingListNotFoundError,
        ShoppingListValidationError,
    ) as exc:
        raise _http_for_shopping_error(exc) from exc
