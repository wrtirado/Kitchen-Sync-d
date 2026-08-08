"""Initial empty migration baseline.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-08-08 20:50:00.000000
"""

from collections.abc import Sequence

revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Household/User tables arrive in the next task.
    pass


def downgrade() -> None:
    pass
