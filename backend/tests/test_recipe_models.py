from app.models import Recipe, RecipeIngredient


def test_recipe_and_ingredient_metadata() -> None:
    recipe = Recipe.__table__
    assert recipe.c.household_id.nullable is False
    assert recipe.c.name.nullable is False
    assert recipe.c.active.nullable is False
    recipe_indexes = {idx.name for idx in recipe.indexes}
    assert "ix_recipes_household_id" in recipe_indexes
    assert "ix_recipes_active" in recipe_indexes

    ingredient = RecipeIngredient.__table__
    assert ingredient.c.recipe_id.nullable is False
    assert ingredient.c.food_item_id.nullable is False
    assert ingredient.c.quantity.nullable is False
    assert ingredient.c.unit.nullable is False
    assert ingredient.c.sort_order.nullable is False
    assert "name" not in ingredient.c
    column_names = set(ingredient.c.keys())
    assert "food_item_id" in column_names
    ingredient_indexes = {idx.name for idx in ingredient.indexes}
    assert "ix_recipe_ingredients_recipe_id" in ingredient_indexes
    assert "ix_recipe_ingredients_food_item_id" in ingredient_indexes
    assert "ix_recipe_ingredients_sort_order" in ingredient_indexes

    fks = {fk.target_fullname for col in ingredient.columns for fk in col.foreign_keys}
    assert "recipes.id" in fks
    assert "food_items.id" in fks
