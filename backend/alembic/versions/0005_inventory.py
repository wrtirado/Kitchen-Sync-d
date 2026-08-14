"""add inventory lots and transactions

Revision ID: 0005_inventory
Revises: 0004_food_items
Create Date: 2026-08-14 09:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0005_inventory"
down_revision: str | None = "0004_food_items"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "inventory_lots",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("household_id", sa.Uuid(), nullable=False),
        sa.Column("food_item_id", sa.Uuid(), nullable=False),
        sa.Column("grocery_trip_id", sa.Uuid(), nullable=True),
        sa.Column("original_quantity", sa.Numeric(14, 4), nullable=False),
        sa.Column("remaining_quantity", sa.Numeric(14, 4), nullable=False),
        sa.Column("canonical_unit", sa.String(length=32), nullable=False),
        sa.Column("total_purchase_cost", sa.Numeric(14, 4), nullable=False),
        sa.Column("unit_cost", sa.Numeric(14, 4), nullable=False),
        sa.Column("purchase_date", sa.Date(), nullable=False),
        sa.Column("expiration_date", sa.Date(), nullable=True),
        sa.Column("storage_location_id", sa.Uuid(), nullable=True),
        sa.Column("store", sa.String(length=255), nullable=True),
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
        sa.CheckConstraint(
            "remaining_quantity >= 0 AND remaining_quantity <= original_quantity",
            name="ck_inventory_lots_remaining_bounds",
        ),
        sa.ForeignKeyConstraint(
            ["food_item_id"],
            ["food_items.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["household_id"],
            ["households.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["storage_location_id"],
            ["storage_locations.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_inventory_lots_household_id"),
        "inventory_lots",
        ["household_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_inventory_lots_food_item_id"),
        "inventory_lots",
        ["food_item_id"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_lots_household_food_item",
        "inventory_lots",
        ["household_id", "food_item_id"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_lots_purchase_date",
        "inventory_lots",
        ["purchase_date"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_lots_expiration_date",
        "inventory_lots",
        ["expiration_date"],
        unique=False,
    )
    op.create_index(
        op.f("ix_inventory_lots_storage_location_id"),
        "inventory_lots",
        ["storage_location_id"],
        unique=False,
    )

    op.create_table(
        "inventory_transactions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("household_id", sa.Uuid(), nullable=False),
        sa.Column("food_item_id", sa.Uuid(), nullable=False),
        sa.Column("inventory_lot_id", sa.Uuid(), nullable=False),
        sa.Column("transaction_type", sa.String(length=32), nullable=False),
        sa.Column("quantity_delta", sa.Numeric(14, 4), nullable=False),
        sa.Column("cost_delta", sa.Numeric(14, 4), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.String(length=64), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["food_item_id"],
            ["food_items.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["household_id"],
            ["households.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["inventory_lot_id"],
            ["inventory_lots.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_inventory_transactions_household_id"),
        "inventory_transactions",
        ["household_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_inventory_transactions_food_item_id"),
        "inventory_transactions",
        ["food_item_id"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_transactions_household_food_item",
        "inventory_transactions",
        ["household_id", "food_item_id"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_transactions_inventory_lot_id",
        "inventory_transactions",
        ["inventory_lot_id"],
        unique=False,
    )
    op.create_index(
        "ix_inventory_transactions_created_at",
        "inventory_transactions",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_inventory_transactions_created_at",
        table_name="inventory_transactions",
    )
    op.drop_index(
        "ix_inventory_transactions_inventory_lot_id",
        table_name="inventory_transactions",
    )
    op.drop_index(
        "ix_inventory_transactions_household_food_item",
        table_name="inventory_transactions",
    )
    op.drop_index(
        op.f("ix_inventory_transactions_food_item_id"),
        table_name="inventory_transactions",
    )
    op.drop_index(
        op.f("ix_inventory_transactions_household_id"),
        table_name="inventory_transactions",
    )
    op.drop_table("inventory_transactions")

    op.drop_index(
        op.f("ix_inventory_lots_storage_location_id"),
        table_name="inventory_lots",
    )
    op.drop_index("ix_inventory_lots_expiration_date", table_name="inventory_lots")
    op.drop_index("ix_inventory_lots_purchase_date", table_name="inventory_lots")
    op.drop_index(
        "ix_inventory_lots_household_food_item",
        table_name="inventory_lots",
    )
    op.drop_index(op.f("ix_inventory_lots_food_item_id"), table_name="inventory_lots")
    op.drop_index(op.f("ix_inventory_lots_household_id"), table_name="inventory_lots")
    op.drop_table("inventory_lots")
