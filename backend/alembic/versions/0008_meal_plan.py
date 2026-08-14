"""add meal plan instances and ingredient snapshots

Revision ID: 0008_meal_plan
Revises: 0007_recipes
Create Date: 2026-08-14 10:00:00.000000
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0008_meal_plan"
down_revision: str | None = "0007_recipes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "meal_plan_instances",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("household_id", sa.Uuid(), nullable=False),
        sa.Column("recipe_id", sa.Uuid(), nullable=False),
        sa.Column("planned_date", sa.Date(), nullable=False),
        sa.Column("meal_type", sa.String(length=16), nullable=False),
        sa.Column("name_snapshot", sa.String(length=255), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="PLANNED",
            nullable=False,
        ),
        sa.Column("cooked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=False),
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
            ["recipe_id"],
            ["recipes.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["created_by"],
            ["users.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_meal_plan_instances_household_id",
        "meal_plan_instances",
        ["household_id"],
    )
    op.create_index(
        "ix_meal_plan_instances_recipe_id",
        "meal_plan_instances",
        ["recipe_id"],
    )
    op.create_index(
        "ix_meal_plan_instances_planned_date",
        "meal_plan_instances",
        ["planned_date"],
    )
    op.create_index(
        "ix_meal_plan_instances_meal_type",
        "meal_plan_instances",
        ["meal_type"],
    )
    op.create_index(
        "ix_meal_plan_instances_household_date",
        "meal_plan_instances",
        ["household_id", "planned_date"],
    )

    op.create_table(
        "meal_plan_ingredients",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("meal_plan_instance_id", sa.Uuid(), nullable=False),
        sa.Column("food_item_id", sa.Uuid(), nullable=False),
        sa.Column("quantity", sa.Numeric(14, 4), nullable=False),
        sa.Column("unit", sa.String(length=32), nullable=False),
        sa.Column("quantity_canonical", sa.Numeric(14, 4), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["meal_plan_instance_id"],
            ["meal_plan_instances.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["food_item_id"],
            ["food_items.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_meal_plan_ingredients_instance_id",
        "meal_plan_ingredients",
        ["meal_plan_instance_id"],
    )
    op.create_index(
        "ix_meal_plan_ingredients_food_item_id",
        "meal_plan_ingredients",
        ["food_item_id"],
    )
    op.create_index(
        "ix_meal_plan_ingredients_sort_order",
        "meal_plan_ingredients",
        ["sort_order"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_meal_plan_ingredients_sort_order",
        table_name="meal_plan_ingredients",
    )
    op.drop_index(
        "ix_meal_plan_ingredients_food_item_id",
        table_name="meal_plan_ingredients",
    )
    op.drop_index(
        "ix_meal_plan_ingredients_instance_id",
        table_name="meal_plan_ingredients",
    )
    op.drop_table("meal_plan_ingredients")
    op.drop_index(
        "ix_meal_plan_instances_household_date",
        table_name="meal_plan_instances",
    )
    op.drop_index(
        "ix_meal_plan_instances_meal_type",
        table_name="meal_plan_instances",
    )
    op.drop_index(
        "ix_meal_plan_instances_planned_date",
        table_name="meal_plan_instances",
    )
    op.drop_index(
        "ix_meal_plan_instances_recipe_id",
        table_name="meal_plan_instances",
    )
    op.drop_index(
        "ix_meal_plan_instances_household_id",
        table_name="meal_plan_instances",
    )
    op.drop_table("meal_plan_instances")
