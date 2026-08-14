from decimal import Decimal
import uuid

from sqlalchemy import Numeric, inspect

from app.db.session import SessionLocal
from app.models import InventoryLot, InventoryTransaction
from app.schemas.inventory import InventoryLotRead, InventoryTransactionRead


def test_inventory_lot_and_transaction_metadata() -> None:
    lot_table = InventoryLot.__table__
    txn_table = InventoryTransaction.__table__

    assert isinstance(lot_table.c.remaining_quantity.type, Numeric)
    assert lot_table.c.remaining_quantity.type.precision == 14
    assert lot_table.c.remaining_quantity.type.scale == 4
    assert isinstance(lot_table.c.unit_cost.type, Numeric)
    assert "ck_inventory_lots_remaining_bounds" in {
        c.name for c in lot_table.constraints if c.name
    }
    assert "grocery_trip_id" in lot_table.c
    assert any(
        str(fk.target_fullname) == "grocery_trips.id"
        for fk in lot_table.c.grocery_trip_id.foreign_keys
    )

    assert "updated_at" not in txn_table.c
    assert "created_at" in txn_table.c
    index_names = {idx.name for idx in lot_table.indexes}
    assert "ix_inventory_lots_household_food_item" in index_names
    txn_indexes = {idx.name for idx in txn_table.indexes}
    assert "ix_inventory_transactions_inventory_lot_id" in txn_indexes

    mapper = inspect(InventoryTransaction)
    assert "updated_at" not in mapper.columns


def test_lot_read_schema_keeps_decimal() -> None:
    from datetime import date, datetime, timezone

    now = datetime.now(timezone.utc)
    payload = InventoryLotRead(
        id=uuid.uuid4(),
        household_id=uuid.uuid4(),
        food_item_id=uuid.uuid4(),
        grocery_trip_id=None,
        original_quantity=Decimal("2.5000"),
        remaining_quantity=Decimal("1.2500"),
        canonical_unit="lb",
        total_purchase_cost=Decimal("10.0000"),
        unit_cost=Decimal("4.0000"),
        purchase_date=date.today(),
        expiration_date=None,
        storage_location_id=None,
        store=None,
        notes=None,
        created_at=now,
        updated_at=now,
    )
    dumped = payload.model_dump()
    assert isinstance(dumped["remaining_quantity"], Decimal)
    assert dumped["remaining_quantity"] == Decimal("1.2500")
    json_payload = payload.model_dump(mode="json")
    assert isinstance(json_payload["remaining_quantity"], str)
    assert json_payload["unit_cost"] == "4.0000"


def test_transaction_read_schema_has_no_updated_at() -> None:
    from datetime import datetime, timezone

    payload = InventoryTransactionRead(
        id=uuid.uuid4(),
        household_id=uuid.uuid4(),
        food_item_id=uuid.uuid4(),
        inventory_lot_id=uuid.uuid4(),
        transaction_type="purchase",
        quantity_delta=Decimal("1"),
        cost_delta=Decimal("2.5"),
        source_type="manual",
        source_id=None,
        reason=None,
        created_by=uuid.uuid4(),
        created_at=datetime.now(timezone.utc),
    )
    assert "updated_at" not in payload.model_dump()
    assert SessionLocal is not None
