from datetime import datetime, timezone
from decimal import Decimal
import uuid

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Uuid,
    func,
)
from sqlalchemy import event
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.food_item import FoodItem
from app.models.household import Household, User
from app.models.inventory_lot import InventoryLot


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# Append-only: application code must never UPDATE or DELETE these rows.
class InventoryTransaction(Base):
    """Immutable inventory mutation history for a lot."""

    __tablename__ = "inventory_transactions"
    __table_args__ = (
        Index(
            "ix_inventory_transactions_household_food_item",
            "household_id",
            "food_item_id",
        ),
        Index("ix_inventory_transactions_inventory_lot_id", "inventory_lot_id"),
        Index("ix_inventory_transactions_created_at", "created_at"),
        Index(
            "ix_inventory_transactions_source",
            "source_type",
            "source_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    household_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("households.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    food_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("food_items.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    inventory_lot_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("inventory_lots.id", ondelete="RESTRICT"),
        nullable=False,
    )
    transaction_type: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity_delta: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
    )
    cost_delta: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
    )
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )
    reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
    )

    household: Mapped[Household] = relationship()
    food_item: Mapped[FoodItem] = relationship()
    lot: Mapped[InventoryLot] = relationship()
    creator: Mapped[User] = relationship()


@event.listens_for(InventoryTransaction, "before_update")
def _forbid_transaction_update(mapper, connection, target) -> None:  # noqa: ARG001
    raise RuntimeError("InventoryTransaction rows are immutable")


@event.listens_for(InventoryTransaction, "before_delete")
def _forbid_transaction_delete(mapper, connection, target) -> None:  # noqa: ARG001
    raise RuntimeError("InventoryTransaction rows are immutable")
