from decimal import Decimal
from typing import Any
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.inventory import (
    ExpiringSoonGroup,
    ExpiringSoonResponse,
    FifoBreakdownRow,
    InventoryAdjustmentCreate,
    InventoryAdjustmentRead,
    InventoryDetailResponse,
    InventoryListItem,
    InventoryListResponse,
    InventoryLocationRead,
    InventoryLotCreate,
    InventoryLotRead,
    InventoryTransactionListResponse,
    InventoryTransactionRead,
    InventoryWasteCreate,
    InventoryWasteRead,
)
from app.services.food_items import FoodItemNotFoundError
from app.services.inventory_adjust import adjust_inventory
from app.services.inventory_aggregates import (
    InventoryAggregate,
    get_aggregate,
    list_aggregates,
)
from app.services.inventory_errors import (
    InsufficientInventoryError,
    InventoryNotFoundError,
    InventoryValidationError,
)
from app.services.inventory_expiration import lot_expiration_fields
from app.services.inventory_lots import create_purchase_lot
from app.services.inventory_queries import (
    list_expiring_soon_lots,
    list_lots_for_item,
    list_transactions_for_item,
)
from app.services.inventory_waste import record_waste


router = APIRouter(prefix="/inventory", tags=["inventory"])


def _http_for_inventory_error(exc: Exception) -> HTTPException:
    if isinstance(exc, (InventoryNotFoundError, FoodItemNotFoundError)):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, InsufficientInventoryError):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "field": "quantity",
                "message": str(exc),
                "code": "insufficient_inventory",
                "shortfall": format(exc.shortfall, "f"),
            },
        )
    if isinstance(exc, InventoryValidationError):
        return HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=exc.to_error_detail(),
        )
    raise exc


def _location_reads(aggregate: InventoryAggregate) -> list[InventoryLocationRead]:
    return [
        InventoryLocationRead(id=loc.id, name=loc.name) for loc in aggregate.locations
    ]


def _list_item(aggregate: InventoryAggregate) -> InventoryListItem:
    return InventoryListItem(
        food_item_id=aggregate.food_item_id,
        name=aggregate.name,
        category_id=aggregate.category_id,
        category_name=aggregate.category_name,
        canonical_unit=aggregate.canonical_unit,
        actual=aggregate.actual,
        allocated=aggregate.allocated,
        available=aggregate.available,
        shortfall=aggregate.shortfall,
        value=aggregate.value,
        locations=_location_reads(aggregate),
        last_purchase_date=aggregate.last_purchase_date,
    )


def _lot_read(lot: Any) -> InventoryLotRead:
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


def _breakdown_rows(rows: list[Any]) -> list[FifoBreakdownRow]:
    return [
        FifoBreakdownRow(
            lot_id=row.lot_id,
            quantity_consumed=row.quantity_consumed,
            cost_consumed=row.cost_consumed,
        )
        for row in rows
    ]


@router.get("", response_model=InventoryListResponse)
def get_inventory(
    sort: str = Query(default="name"),
    storage_location_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InventoryListResponse:
    rows = list_aggregates(
        db,
        current_user.household_id,
        sort=sort,
        storage_location_id=storage_location_id,
    )
    items = [_list_item(row) for row in rows]
    return InventoryListResponse(
        items=items,
        total_value=sum((row.value for row in rows), start=Decimal("0")),
    )


@router.get("/expiring-soon", response_model=ExpiringSoonResponse)
def get_expiring_soon(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpiringSoonResponse:
    lots = list_expiring_soon_lots(db, current_user.household_id)
    grouped: dict[uuid.UUID, ExpiringSoonGroup] = {}
    order: list[uuid.UUID] = []
    for lot in lots:
        food_item = lot.food_item
        if lot.food_item_id not in grouped:
            grouped[lot.food_item_id] = ExpiringSoonGroup(
                food_item_id=lot.food_item_id,
                food_item_name=food_item.name,
                canonical_unit=food_item.canonical_unit,
                lots=[],
            )
            order.append(lot.food_item_id)
        grouped[lot.food_item_id].lots.append(_lot_read(lot))
    return ExpiringSoonResponse(items=[grouped[item_id] for item_id in order])


@router.post(
    "/adjustments",
    response_model=InventoryAdjustmentRead,
    status_code=status.HTTP_201_CREATED,
)
def post_adjustment(
    payload: InventoryAdjustmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InventoryAdjustmentRead:
    try:
        result = adjust_inventory(
            db,
            current_user.household_id,
            current_user.id,
            payload.food_item_id,
            payload.quantity_delta,
            payload.reason,
            payload.notes,
            payload.canonical_unit,
        )
    except (
        InventoryNotFoundError,
        InventoryValidationError,
        InsufficientInventoryError,
        FoodItemNotFoundError,
    ) as exc:
        raise _http_for_inventory_error(exc) from exc
    return InventoryAdjustmentRead(
        food_item_id=result["food_item_id"],
        quantity_delta=result["quantity_delta"],
        canonical_unit=result["canonical_unit"],
        reason=result["reason"],
        notes=result["notes"],
        fifo_breakdown=_breakdown_rows(result["fifo_breakdown"]),
        actual=result["actual"],
        value=result["value"],
    )


@router.post(
    "/waste",
    response_model=InventoryWasteRead,
    status_code=status.HTTP_201_CREATED,
)
def post_waste(
    payload: InventoryWasteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InventoryWasteRead:
    try:
        result = record_waste(
            db,
            current_user.household_id,
            current_user.id,
            payload.food_item_id,
            payload.quantity,
            payload.reason.value,
            payload.notes,
            payload.canonical_unit,
        )
    except (
        InventoryNotFoundError,
        InventoryValidationError,
        InsufficientInventoryError,
        FoodItemNotFoundError,
    ) as exc:
        raise _http_for_inventory_error(exc) from exc
    return InventoryWasteRead(
        food_item_id=result["food_item_id"],
        quantity=result["quantity"],
        canonical_unit=result["canonical_unit"],
        reason=result["reason"],
        notes=result["notes"],
        cost_wasted=result["cost_wasted"],
        fifo_breakdown=_breakdown_rows(result["fifo_breakdown"]),
        actual=result["actual"],
        value=result["value"],
    )


@router.post(
    "/lots",
    response_model=InventoryLotRead,
    status_code=status.HTTP_201_CREATED,
)
def post_lot(
    payload: InventoryLotCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InventoryLotRead:
    try:
        lot = create_purchase_lot(
            db,
            current_user.household_id,
            current_user.id,
            food_item_id=payload.food_item_id,
            original_quantity=payload.original_quantity,
            total_purchase_cost=payload.total_purchase_cost,
            canonical_unit=payload.canonical_unit,
            purchase_date=payload.purchase_date,
            expiration_date=payload.expiration_date,
            storage_location_id=payload.storage_location_id,
            store=payload.store,
            notes=payload.notes,
        )
    except (
        InventoryNotFoundError,
        InventoryValidationError,
        FoodItemNotFoundError,
    ) as exc:
        raise _http_for_inventory_error(exc) from exc
    lot = db.merge(lot)
    if lot.storage_location_id is not None:
        db.refresh(lot, attribute_names=["storage_location"])
    return _lot_read(lot)


@router.get("/{food_item_id}", response_model=InventoryDetailResponse)
def get_inventory_item(
    food_item_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InventoryDetailResponse:
    try:
        aggregate = get_aggregate(db, current_user.household_id, food_item_id)
    except FoodItemNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    lots = list_lots_for_item(db, current_user.household_id, food_item_id)
    txns, _total = list_transactions_for_item(
        db,
        current_user.household_id,
        food_item_id,
        limit=20,
        offset=0,
    )
    return InventoryDetailResponse(
        food_item_id=aggregate.food_item_id,
        name=aggregate.name,
        category_id=aggregate.category_id,
        category_name=aggregate.category_name,
        canonical_unit=aggregate.canonical_unit,
        actual=aggregate.actual,
        allocated=aggregate.allocated,
        available=aggregate.available,
        shortfall=aggregate.shortfall,
        value=aggregate.value,
        locations=_location_reads(aggregate),
        last_purchase_date=aggregate.last_purchase_date,
        lots=[_lot_read(lot) for lot in lots],
        recent_transactions=[
            InventoryTransactionRead.model_validate(txn) for txn in txns
        ],
    )


@router.get(
    "/{food_item_id}/transactions",
    response_model=InventoryTransactionListResponse,
)
def get_inventory_transactions(
    food_item_id: uuid.UUID,
    transaction_type: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InventoryTransactionListResponse:
    try:
        get_aggregate(db, current_user.household_id, food_item_id)
    except FoodItemNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    items, total = list_transactions_for_item(
        db,
        current_user.household_id,
        food_item_id,
        transaction_type=transaction_type,
        limit=limit,
        offset=offset,
    )
    return InventoryTransactionListResponse(
        items=[InventoryTransactionRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )
