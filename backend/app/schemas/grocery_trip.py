from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
import uuid

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.inventory import InventoryLotRead, Money


class InlineFoodItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    category_id: uuid.UUID
    canonical_unit: str = Field(min_length=1, max_length=32)
    notes: str | None = None


class PurchaseLineCreate(BaseModel):
    food_item_id: uuid.UUID | None = None
    inline_food_item: InlineFoodItemCreate | None = None
    actual_qty: Money | None = None
    actual_total_price: Money | None = None
    quantity_unit: str | None = Field(default=None, max_length=32)
    storage_location_id: uuid.UUID | None = None
    expiration_date: date | None = None

    @model_validator(mode="after")
    def stub_or_complete_line(self) -> "PurchaseLineCreate":
        empty_identity = self.food_item_id is None and self.inline_food_item is None
        empty_amounts = self.actual_qty is None and self.actual_total_price is None
        if empty_identity and empty_amounts:
            return self
        if self.food_item_id is not None and self.inline_food_item is not None:
            raise ValueError("Provide food_item_id or inline_food_item, not both")
        if empty_identity:
            raise ValueError("Each purchase line needs food_item_id or inline_food_item")
        if self.actual_qty is None or self.actual_qty <= 0:
            raise ValueError("actual_qty must be greater than zero")
        if self.actual_total_price is None or self.actual_total_price <= 0:
            raise ValueError("actual_total_price must be greater than zero")
        return self

    def is_stub(self) -> bool:
        return (
            self.food_item_id is None
            and self.inline_food_item is None
            and self.actual_qty is None
            and self.actual_total_price is None
        )


class GroceryTripCreate(BaseModel):
    store: str = Field(min_length=1, max_length=255)
    purchase_date: date
    notes: str | None = None
    purchase_lines: list[PurchaseLineCreate] = Field(default_factory=list)
    prefill_source: str | None = Field(default=None, max_length=64)


@dataclass(frozen=True, slots=True)
class InlineFoodItemCommand:
    name: str
    category_id: uuid.UUID
    canonical_unit: str
    notes: str | None


@dataclass(frozen=True, slots=True)
class PurchaseLineCommand:
    food_item_id: uuid.UUID | None
    inline_food_item: InlineFoodItemCommand | None
    actual_qty: Decimal
    actual_total_price: Decimal
    quantity_unit: str | None
    storage_location_id: uuid.UUID | None
    expiration_date: date | None


@dataclass(frozen=True, slots=True)
class GroceryTripCommand:
    store: str
    purchase_date: date
    notes: str | None
    purchase_lines: tuple[PurchaseLineCommand, ...]
    prefill_source: str | None = None


def normalize_trip_create(payload: GroceryTripCreate) -> GroceryTripCommand:
    """Drop empty starter/stub rows and build the canonical service command."""
    lines: list[PurchaseLineCommand] = []
    for line in payload.purchase_lines:
        if line.is_stub():
            continue
        inline = None
        if line.inline_food_item is not None:
            inline = InlineFoodItemCommand(
                name=line.inline_food_item.name,
                category_id=line.inline_food_item.category_id,
                canonical_unit=line.inline_food_item.canonical_unit,
                notes=line.inline_food_item.notes,
            )
        assert line.actual_qty is not None
        assert line.actual_total_price is not None
        lines.append(
            PurchaseLineCommand(
                food_item_id=line.food_item_id,
                inline_food_item=inline,
                actual_qty=line.actual_qty,
                actual_total_price=line.actual_total_price,
                quantity_unit=line.quantity_unit,
                storage_location_id=line.storage_location_id,
                expiration_date=line.expiration_date,
            )
        )
    if not lines:
        raise ValueError("At least one purchase line is required")
    notes = payload.notes.strip() if payload.notes is not None else None
    if notes == "":
        notes = None
    return GroceryTripCommand(
        store=payload.store.strip(),
        purchase_date=payload.purchase_date,
        notes=notes,
        purchase_lines=tuple(lines),
        prefill_source=payload.prefill_source,
    )


class GroceryTripListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    household_id: uuid.UUID
    store: str
    purchase_date: date
    notes: str | None
    created_by: uuid.UUID
    created_at: datetime
    line_count: int
    total_cost: Money


class GroceryTripListResponse(BaseModel):
    items: list[GroceryTripListItem]


class GroceryTripRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    household_id: uuid.UUID
    store: str
    purchase_date: date
    notes: str | None
    created_by: uuid.UUID
    created_at: datetime
    line_count: int
    total_cost: Money
    lots: list[InventoryLotRead]
