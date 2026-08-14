"""add grocery_trips and inventory_lots FK

Revision ID: 0006_grocery_trips
Revises: 0005_inventory
Create Date: 2026-08-14 09:30:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0006_grocery_trips"
down_revision: str | None = "0005_inventory"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "grocery_trips",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("household_id", sa.Uuid(), nullable=False),
        sa.Column("store", sa.String(length=255), nullable=False),
        sa.Column("purchase_date", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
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
            ["household_id"],
            ["households.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_grocery_trips_household_id"),
        "grocery_trips",
        ["household_id"],
        unique=False,
    )
    op.create_index(
        "ix_grocery_trips_household_purchase_date",
        "grocery_trips",
        ["household_id", "purchase_date"],
        unique=False,
    )
    op.create_index(
        op.f("ix_inventory_lots_grocery_trip_id"),
        "inventory_lots",
        ["grocery_trip_id"],
        unique=False,
    )
    op.create_foreign_key(
        "fk_inventory_lots_grocery_trip_id",
        "inventory_lots",
        "grocery_trips",
        ["grocery_trip_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_inventory_lots_grocery_trip_id",
        "inventory_lots",
        type_="foreignkey",
    )
    op.drop_index(
        op.f("ix_inventory_lots_grocery_trip_id"),
        table_name="inventory_lots",
    )
    op.drop_index(
        "ix_grocery_trips_household_purchase_date",
        table_name="grocery_trips",
    )
    op.drop_index(
        op.f("ix_grocery_trips_household_id"),
        table_name="grocery_trips",
    )
    op.drop_table("grocery_trips")
