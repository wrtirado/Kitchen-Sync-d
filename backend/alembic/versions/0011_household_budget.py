"""add household weekly food budget

Revision ID: 0011_household_budget
Revises: 0010_cooked_meals
Create Date: 2026-08-15 08:15:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0011_household_budget"
down_revision: str | None = "0010_cooked_meals"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "households",
        sa.Column("weekly_food_budget", sa.Numeric(14, 4), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("households", "weekly_food_budget")
