from datetime import date, datetime, timezone
from decimal import Decimal
import enum
import uuid

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.food_item import FoodItem
from app.models.household import Household, User
from app.models.recipe import Recipe


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class MealPlanStatus(str, enum.Enum):
    PLANNED = "PLANNED"
    COOKED = "COOKED"
    CANCELLED = "CANCELLED"


class MealType(str, enum.Enum):
    BREAKFAST = "BREAKFAST"
    LUNCH = "LUNCH"
    DINNER = "DINNER"
    SNACK = "SNACK"


class MealPlanInstance(Base):
    """Planned meal cloned from a recipe template. Snapshots are authoritative."""

    __tablename__ = "meal_plan_instances"
    __table_args__ = (
        Index("ix_meal_plan_instances_household_id", "household_id"),
        Index("ix_meal_plan_instances_recipe_id", "recipe_id"),
        Index("ix_meal_plan_instances_planned_date", "planned_date"),
        Index("ix_meal_plan_instances_meal_type", "meal_type"),
        Index("ix_meal_plan_instances_cooked_at", "cooked_at"),
        Index(
            "ix_meal_plan_instances_household_date",
            "household_id",
            "planned_date",
        ),
        Index(
            "ix_meal_plan_instances_household_status",
            "household_id",
            "status",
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
    recipe_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("recipes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    planned_date: Mapped[date] = mapped_column(Date, nullable=False)
    meal_type: Mapped[MealType] = mapped_column(
        Enum(MealType, name="meal_type", native_enum=False, length=16),
        nullable=False,
    )
    name_snapshot: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[MealPlanStatus] = mapped_column(
        Enum(
            MealPlanStatus,
            name="meal_plan_status",
            native_enum=False,
            length=16,
            validate_strings=True,
        ),
        nullable=False,
        default=MealPlanStatus.PLANNED,
        server_default=MealPlanStatus.PLANNED.value,
    )
    cooked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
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
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        server_default=func.now(),
        onupdate=utc_now,
    )

    household: Mapped[Household] = relationship()
    recipe: Mapped[Recipe] = relationship()
    creator: Mapped[User] = relationship()
    ingredients: Mapped[list["MealPlanIngredient"]] = relationship(
        back_populates="instance",
        cascade="all, delete-orphan",
        order_by="MealPlanIngredient.sort_order",
    )
    cooked_cost: Mapped["CookedMealCost | None"] = relationship(
        back_populates="instance",
        uselist=False,
        cascade="all, delete-orphan",
    )
    corrections: Mapped[list["MealCorrection"]] = relationship(
        back_populates="instance",
        cascade="all, delete-orphan",
        order_by="MealCorrection.created_at",
    )


class MealPlanIngredient(Base):
    """Independent ingredient snapshot for a planned meal. Not a template FK."""

    __tablename__ = "meal_plan_ingredients"
    __table_args__ = (
        Index("ix_meal_plan_ingredients_instance_id", "meal_plan_instance_id"),
        Index("ix_meal_plan_ingredients_food_item_id", "food_item_id"),
        Index("ix_meal_plan_ingredients_sort_order", "sort_order"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    meal_plan_instance_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("meal_plan_instances.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    food_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("food_items.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    unit: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity_canonical: Mapped[Decimal] = mapped_column(
        Numeric(14, 4),
        nullable=False,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    instance: Mapped[MealPlanInstance] = relationship(back_populates="ingredients")
    food_item: Mapped[FoodItem] = relationship()
