from app.models import MealPlanIngredient, MealPlanInstance, MealPlanStatus, MealType


def test_meal_plan_instance_and_ingredient_metadata() -> None:
    instance = MealPlanInstance.__table__
    assert instance.c.household_id.nullable is False
    assert instance.c.recipe_id.nullable is False
    assert instance.c.planned_date.nullable is False
    assert instance.c.meal_type.nullable is False
    assert instance.c.name_snapshot.nullable is False
    assert instance.c.status.nullable is False
    assert instance.c.cooked_at.nullable is True
    assert instance.c.created_by.nullable is False
    indexes = {idx.name for idx in instance.indexes}
    assert "ix_meal_plan_instances_household_id" in indexes
    assert "ix_meal_plan_instances_recipe_id" in indexes
    assert "ix_meal_plan_instances_planned_date" in indexes
    assert "ix_meal_plan_instances_meal_type" in indexes

    ingredient = MealPlanIngredient.__table__
    assert ingredient.c.meal_plan_instance_id.nullable is False
    assert ingredient.c.food_item_id.nullable is False
    assert ingredient.c.quantity.nullable is False
    assert ingredient.c.unit.nullable is False
    assert ingredient.c.quantity_canonical.nullable is False
    assert "recipe_id" not in ingredient.c
    indexes = {idx.name for idx in ingredient.indexes}
    assert "ix_meal_plan_ingredients_instance_id" in indexes
    assert "ix_meal_plan_ingredients_food_item_id" in indexes

    fks = {fk.target_fullname for col in ingredient.columns for fk in col.foreign_keys}
    assert "meal_plan_instances.id" in fks
    assert "food_items.id" in fks
    assert "recipe_ingredients.id" not in fks


def test_status_and_meal_type_enums() -> None:
    assert {member.value for member in MealPlanStatus} == {
        "PLANNED",
        "COOKED",
        "CANCELLED",
    }
    assert {member.value for member in MealType} == {
        "BREAKFAST",
        "LUNCH",
        "DINNER",
        "SNACK",
    }
    try:
        MealPlanStatus("NOPE")
        raise AssertionError("invalid status should fail")
    except ValueError:
        pass
