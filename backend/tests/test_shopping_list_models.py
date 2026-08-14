from app.models import ShoppingListItem, ShoppingListSourceType


def test_shopping_list_item_metadata() -> None:
    table = ShoppingListItem.__table__
    assert table.c.household_id.nullable is False
    assert table.c.food_item_id.nullable is False
    assert table.c.source_type.nullable is False
    assert table.c.required_quantity.nullable is False
    assert table.c.unit.nullable is False
    assert table.c.manual_quantity.nullable is True
    assert table.c.checked.nullable is False
    assert table.c.notes.nullable is True
    assert "actual" not in table.c
    assert "allocated" not in table.c
    assert "available" not in table.c
    names = {constraint.name for constraint in table.constraints}
    assert "uq_shopping_list_items_household_food_source" in names
    indexes = {idx.name for idx in table.indexes}
    assert "ix_shopping_list_items_household_id" in indexes
    assert "ix_shopping_list_items_food_item_id" in indexes
    assert "ix_shopping_list_items_household_food" in indexes


def test_source_type_enum() -> None:
    assert {member.value for member in ShoppingListSourceType} == {
        "MEAL_PLAN_DERIVED",
        "MANUAL",
    }
    try:
        ShoppingListSourceType("STOCK")
        raise AssertionError("invalid source_type should fail")
    except ValueError:
        pass
