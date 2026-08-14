from datetime import datetime, timezone
from decimal import Decimal
import uuid

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.household import Household, User
from app.models.meal_plan import MealPlanInstance


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CookedMealCost(Base):
    """Read-oriented finalized actual cost for a cooked meal instance."""

    __tablename__ = "cooked_meal_costs"
    __table_args__ = (
        UniqueConstraint(
            "meal_plan_instance_id",
            name="uq_cooked_meal_costs_instance_id",
        ),
        Index("ix_cooked_meal_costs_instance_id", "meal_plan_instance_id"),
        Index("ix_cooked_meal_costs_household_id", "household_id"),
        Index("ix_cooked_meal_costs_finalized_at", "finalized_at"),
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
    meal_plan_instance_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("meal_plan_instances.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    total_actual_cost: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
    )
    finalized_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
    )

    household: Mapped[Household] = relationship()
    instance: Mapped[MealPlanInstance] = relationship(
        back_populates="cooked_cost",
    )


class MealCorrection(Base):
    """Immutable audit row for a cooked-meal correction event."""

    __tablename__ = "meal_corrections"
    __table_args__ = (
        Index("ix_meal_corrections_instance_id", "meal_plan_instance_id"),
        Index("ix_meal_corrections_household_id", "household_id"),
        Index("ix_meal_corrections_created_at", "created_at"),
        Index("ix_meal_corrections_created_by", "created_by"),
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
    )
    meal_plan_instance_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("meal_plan_instances.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    before_state: Mapped[dict] = mapped_column(JSONB, nullable=False)
    after_state: Mapped[dict] = mapped_column(JSONB, nullable=False)
    total_actual_cost_before: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
    )
    total_actual_cost_after: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
    )

    household: Mapped[Household] = relationship()
    instance: Mapped[MealPlanInstance] = relationship(
        back_populates="corrections",
    )
    creator: Mapped[User] = relationship()
