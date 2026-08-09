"""add_storage_locations_table

Revision ID: 0003_storage_locations
Revises: 0002_food_categories
Create Date: 2026-08-09 04:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0003_storage_locations"
down_revision: str | None = "0002_food_categories"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "storage_locations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("household_id", sa.Uuid(), nullable=False),
        sa.Column("parent_location_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column(
            "sort_order",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column(
            "active",
            sa.Boolean(),
            server_default="true",
            nullable=False,
        ),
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
            ["parent_location_id"],
            ["storage_locations.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_storage_locations_household_id"),
        "storage_locations",
        ["household_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_storage_locations_parent_location_id"),
        "storage_locations",
        ["parent_location_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_storage_locations_parent_location_id"),
        table_name="storage_locations",
    )
    op.drop_index(
        op.f("ix_storage_locations_household_id"),
        table_name="storage_locations",
    )
    op.drop_table("storage_locations")
