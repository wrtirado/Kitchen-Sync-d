from datetime import datetime, timezone
from decimal import Decimal
import enum
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.food_item import FoodItem
from app.models.household import Household


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ShoppingListSourceType(str, enum.Enum):
    MEAL_PLAN_DERIVED = "MEAL_PLAN_DERIVED"
    MANUAL = "MANUAL"


class ShoppingListItem(Base):
    """One line on the household's single active shopping list."""

    __tablename__ = "shopping_list_items"
    __table_args__ = (
        UniqueConstraint(
            "household_id",
            "food_item_id",
            "source_type",
            name="uq_shopping_list_items_household_food_source",
        ),
        Index("ix_shopping_list_items_household_id", "household_id"),
        Index("ix_shopping_list_items_food_item_id", "food_item_id"),
        Index(
            "ix_shopping_list_items_household_food",
            "household_id",
            "food_item_id",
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
    source_type: Mapped[ShoppingListSourceType] = mapped_column(
        Enum(
            ShoppingListSourceType,
            name="shopping_list_source_type",
            native_enum=False,
            length=32,
        ),
        nullable=False,
    )
    required_quantity: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
    )
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    manual_quantity: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 4),
        nullable=True,
    )
    checked: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
        onupdate=utc_now,
    )

    household: Mapped[Household] = relationship()
    food_item: Mapped[FoodItem] = relationship()
