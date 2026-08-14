"""add shopping list items

Revision ID: 0009_shopping_list
Revises: 0008_meal_plan
Create Date: 2026-08-14 16:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0009_shopping_list"
down_revision: str | None = "0008_meal_plan"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "shopping_list_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("household_id", sa.Uuid(), nullable=False),
        sa.Column("food_item_id", sa.Uuid(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("required_quantity", sa.Numeric(14, 4), nullable=False),
        sa.Column("unit", sa.String(length=32), nullable=False),
        sa.Column("manual_quantity", sa.Numeric(14, 4), nullable=True),
        sa.Column(
            "checked",
            sa.Boolean(),
            server_default="false",
            nullable=False,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["household_id"],
            ["households.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["food_item_id"],
            ["food_items.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "household_id",
            "food_item_id",
            "source_type",
            name="uq_shopping_list_items_household_food_source",
        ),
        sa.CheckConstraint(
            "source_type IN ('MEAL_PLAN_DERIVED', 'MANUAL')",
            name="ck_shopping_list_items_source_type",
        ),
    )
    op.create_index(
        "ix_shopping_list_items_household_id",
        "shopping_list_items",
        ["household_id"],
    )
    op.create_index(
        "ix_shopping_list_items_food_item_id",
        "shopping_list_items",
        ["food_item_id"],
    )
    op.create_index(
        "ix_shopping_list_items_household_food",
        "shopping_list_items",
        ["household_id", "food_item_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_shopping_list_items_household_food",
        table_name="shopping_list_items",
    )
    op.drop_index(
        "ix_shopping_list_items_food_item_id",
        table_name="shopping_list_items",
    )
    op.drop_index(
        "ix_shopping_list_items_household_id",
        table_name="shopping_list_items",
    )
    op.drop_table("shopping_list_items")
