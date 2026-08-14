"""add cooked meal cost, corrections, and cook tracing indexes

Revision ID: 0010_cooked_meals
Revises: 0009_shopping_list
Create Date: 2026-08-14 16:45:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0010_cooked_meals"
down_revision: str | None = "0009_shopping_list"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_meal_plan_instances_cooked_at",
        "meal_plan_instances",
        ["cooked_at"],
    )
    op.create_index(
        "ix_meal_plan_instances_household_status",
        "meal_plan_instances",
        ["household_id", "status"],
    )
    op.create_index(
        "ix_inventory_transactions_source",
        "inventory_transactions",
        ["source_type", "source_id"],
    )

    op.create_table(
        "cooked_meal_costs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("household_id", sa.Uuid(), nullable=False),
        sa.Column("meal_plan_instance_id", sa.Uuid(), nullable=False),
        sa.Column("total_actual_cost", sa.Numeric(14, 4), nullable=False),
        sa.Column(
            "finalized_at",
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
            ["meal_plan_instance_id"],
            ["meal_plan_instances.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "meal_plan_instance_id",
            name="uq_cooked_meal_costs_instance_id",
        ),
    )
    op.create_index(
        "ix_cooked_meal_costs_instance_id",
        "cooked_meal_costs",
        ["meal_plan_instance_id"],
        unique=True,
    )
    op.create_index(
        "ix_cooked_meal_costs_household_id",
        "cooked_meal_costs",
        ["household_id"],
    )
    op.create_index(
        "ix_cooked_meal_costs_finalized_at",
        "cooked_meal_costs",
        ["finalized_at"],
    )

    op.create_table(
        "meal_corrections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("household_id", sa.Uuid(), nullable=False),
        sa.Column("meal_plan_instance_id", sa.Uuid(), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("before_state", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("after_state", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("total_actual_cost_before", sa.Numeric(14, 4), nullable=False),
        sa.Column("total_actual_cost_after", sa.Numeric(14, 4), nullable=False),
        sa.Column(
            "created_at",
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
            ["meal_plan_instance_id"],
            ["meal_plan_instances.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_meal_corrections_instance_id",
        "meal_corrections",
        ["meal_plan_instance_id"],
    )
    op.create_index(
        "ix_meal_corrections_household_id",
        "meal_corrections",
        ["household_id"],
    )
    op.create_index(
        "ix_meal_corrections_created_at",
        "meal_corrections",
        ["created_at"],
    )
    op.create_index(
        "ix_meal_corrections_created_by",
        "meal_corrections",
        ["created_by"],
    )


def downgrade() -> None:
    op.drop_index("ix_meal_corrections_created_by", table_name="meal_corrections")
    op.drop_index("ix_meal_corrections_created_at", table_name="meal_corrections")
    op.drop_index("ix_meal_corrections_household_id", table_name="meal_corrections")
    op.drop_index("ix_meal_corrections_instance_id", table_name="meal_corrections")
    op.drop_table("meal_corrections")

    op.drop_index("ix_cooked_meal_costs_finalized_at", table_name="cooked_meal_costs")
    op.drop_index("ix_cooked_meal_costs_household_id", table_name="cooked_meal_costs")
    op.drop_index("ix_cooked_meal_costs_instance_id", table_name="cooked_meal_costs")
    op.drop_table("cooked_meal_costs")

    op.drop_index(
        "ix_inventory_transactions_source",
        table_name="inventory_transactions",
    )
    op.drop_index(
        "ix_meal_plan_instances_household_status",
        table_name="meal_plan_instances",
    )
    op.drop_index(
        "ix_meal_plan_instances_cooked_at",
        table_name="meal_plan_instances",
    )
