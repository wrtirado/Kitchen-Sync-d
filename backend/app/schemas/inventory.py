from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal
import uuid

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PlainSerializer,
    model_validator,
)


def _to_decimal(value: object) -> Decimal:
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


Money = Annotated[
    Decimal,
    BeforeValidator(_to_decimal),
    PlainSerializer(lambda v: format(v, "f"), return_type=str, when_used="json"),
]


class TransactionType(StrEnum):
    PURCHASE = "purchase"
    MANUAL_ADJUSTMENT = "manual_adjustment"
    WASTE = "waste"


class WasteReason(StrEnum):
    SPOILED = "Spoiled"
    DISCARDED = "Discarded"
    GIVEAWAY = "Giveaway"
    CORRECTION = "Correction"


class InventoryLocationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


class InventoryLotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    household_id: uuid.UUID
    food_item_id: uuid.UUID
    grocery_trip_id: uuid.UUID | None
    original_quantity: Money
    remaining_quantity: Money
    canonical_unit: str
    total_purchase_cost: Money
    unit_cost: Money
    purchase_date: date
    expiration_date: date | None
    storage_location_id: uuid.UUID | None
    store: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    expiration_status: Literal["expired", "expiring_soon", "ok", "no_expiration"] | None = (
        None
    )
    days_until_expiration: int | None = None
    storage_location: InventoryLocationRead | None = None


class InventoryTransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    household_id: uuid.UUID
    food_item_id: uuid.UUID
    inventory_lot_id: uuid.UUID
    transaction_type: str
    quantity_delta: Money
    cost_delta: Money
    source_type: str
    source_id: uuid.UUID | None
    reason: str | None
    created_by: uuid.UUID
    created_at: datetime


class FifoBreakdownRow(BaseModel):
    lot_id: uuid.UUID
    quantity_consumed: Money
    cost_consumed: Money


class InventoryListItem(BaseModel):
    food_item_id: uuid.UUID
    name: str
    category_id: uuid.UUID
    category_name: str
    canonical_unit: str
    actual: Money
    allocated: Money
    available: Money
    shortfall: Money
    value: Money
    locations: list[InventoryLocationRead]
    last_purchase_date: date | None


class InventoryListResponse(BaseModel):
    items: list[InventoryListItem]
    total_value: Money


class InventoryDetailResponse(BaseModel):
    food_item_id: uuid.UUID
    name: str
    category_id: uuid.UUID
    category_name: str
    canonical_unit: str
    actual: Money
    allocated: Money
    available: Money
    shortfall: Money
    value: Money
    locations: list[InventoryLocationRead]
    last_purchase_date: date | None
    lots: list[InventoryLotRead]
    recent_transactions: list[InventoryTransactionRead]


class InventoryTransactionListResponse(BaseModel):
    items: list[InventoryTransactionRead]
    total: int
    limit: int
    offset: int


class InventoryAdjustmentCreate(BaseModel):
    food_item_id: uuid.UUID
    quantity_delta: Money
    canonical_unit: str = Field(min_length=1, max_length=32)
    reason: str = Field(min_length=1, max_length=64)
    notes: str | None = None

    @model_validator(mode="after")
    def reject_zero_delta(self) -> "InventoryAdjustmentCreate":
        if self.quantity_delta == 0:
            raise ValueError("quantity_delta must be nonzero")
        return self


class InventoryAdjustmentRead(BaseModel):
    food_item_id: uuid.UUID
    quantity_delta: Money
    canonical_unit: str
    reason: str
    notes: str | None
    fifo_breakdown: list[FifoBreakdownRow]
    actual: Money
    value: Money


class InventoryWasteCreate(BaseModel):
    food_item_id: uuid.UUID
    quantity: Money = Field(gt=0)
    canonical_unit: str = Field(min_length=1, max_length=32)
    reason: WasteReason
    notes: str | None = None


class InventoryWasteRead(BaseModel):
    food_item_id: uuid.UUID
    quantity: Money
    canonical_unit: str
    reason: WasteReason
    notes: str | None
    cost_wasted: Money
    fifo_breakdown: list[FifoBreakdownRow]
    actual: Money
    value: Money


class InventoryLotCreate(BaseModel):
    food_item_id: uuid.UUID
    original_quantity: Money = Field(gt=0)
    total_purchase_cost: Money = Field(ge=0)
    canonical_unit: str = Field(min_length=1, max_length=32)
    purchase_date: date
    expiration_date: date | None = None
    storage_location_id: uuid.UUID | None = None
    store: str | None = Field(default=None, max_length=255)
    notes: str | None = None

    @model_validator(mode="after")
    def expiration_not_before_purchase(self) -> "InventoryLotCreate":
        if (
            self.expiration_date is not None
            and self.expiration_date < self.purchase_date
        ):
            raise ValueError("expiration_date cannot be before purchase_date")
        return self


class ExpiringSoonLot(BaseModel):
    lot: InventoryLotRead
    food_item_id: uuid.UUID
    food_item_name: str
    canonical_unit: str


class ExpiringSoonGroup(BaseModel):
    food_item_id: uuid.UUID
    food_item_name: str
    canonical_unit: str
    lots: list[InventoryLotRead]


class ExpiringSoonResponse(BaseModel):
    items: list[ExpiringSoonGroup]
