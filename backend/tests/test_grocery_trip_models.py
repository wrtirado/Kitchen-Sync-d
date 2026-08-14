from app.models import GroceryTrip, InventoryLot


def test_grocery_trip_metadata() -> None:
    table = GroceryTrip.__table__
    assert table.c.store.nullable is False
    assert table.c.purchase_date.nullable is False
    assert table.c.household_id.nullable is False
    assert table.c.created_by.nullable is False
    index_names = {idx.name for idx in table.indexes}
    assert "ix_grocery_trips_household_purchase_date" in index_names

    lot_fks = {fk.target_fullname for fk in InventoryLot.__table__.c.grocery_trip_id.foreign_keys}
    assert "grocery_trips.id" in lot_fks
