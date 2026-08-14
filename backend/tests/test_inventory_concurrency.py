from decimal import Decimal
import threading

from app.db.session import SessionLocal
from app.services.inventory_adjust import adjust_inventory
from app.services.inventory_errors import InsufficientInventoryError
from tests.inventory_helpers import add_lot, make_household_item


def test_concurrent_issues_serialize_with_for_update() -> None:
    db, household, item, _locations, user = make_household_item()
    try:
        lot = add_lot(db, household.id, item.id, qty="5", unit_cost="1")
        household_id = household.id
        item_id = item.id
        user_id = user.id
        lot_id = lot.id
    finally:
        db.close()

    errors: list[Exception] = []
    barrier = threading.Barrier(2)

    def consume_all() -> None:
        session = SessionLocal()
        try:
            barrier.wait(timeout=10)
            adjust_inventory(
                session,
                household_id,
                user_id,
                item_id,
                Decimal("-5"),
                "Concurrent",
                None,
                "lb",
            )
        except Exception as exc:  # noqa: BLE001 — collect either outcome
            errors.append(exc)
        finally:
            session.close()

    t1 = threading.Thread(target=consume_all)
    t2 = threading.Thread(target=consume_all)
    t1.start()
    t2.start()
    t1.join(timeout=30)
    t2.join(timeout=30)

    verify = SessionLocal()
    try:
        from app.models import InventoryLot

        remaining = verify.get(InventoryLot, lot_id)
        assert remaining is not None
        assert remaining.remaining_quantity == Decimal("0.0000")
        assert remaining.remaining_quantity >= 0
        assert any(isinstance(err, InsufficientInventoryError) for err in errors)
        assert len(errors) == 1
    finally:
        verify.close()
