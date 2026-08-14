from decimal import Decimal
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import GroceryTrip, InventoryLot
from app.services.grocery_trip_errors import GroceryTripNotFoundError
from app.services.inventory_expiration import lot_expiration_fields


def list_grocery_trips(db: Session, household_id: uuid.UUID) -> list[GroceryTrip]:
    statement = (
        select(GroceryTrip)
        .where(GroceryTrip.household_id == household_id)
        .options(selectinload(GroceryTrip.lots).selectinload(InventoryLot.storage_location))
        .order_by(GroceryTrip.purchase_date.desc(), GroceryTrip.created_at.desc())
    )
    return list(db.scalars(statement).unique().all())


def get_grocery_trip(
    db: Session,
    household_id: uuid.UUID,
    trip_id: uuid.UUID,
) -> GroceryTrip | None:
    statement = (
        select(GroceryTrip)
        .where(
            GroceryTrip.household_id == household_id,
            GroceryTrip.id == trip_id,
        )
        .options(selectinload(GroceryTrip.lots).selectinload(InventoryLot.storage_location))
    )
    return db.scalars(statement).unique().first()


def get_grocery_trip_or_raise(
    db: Session,
    household_id: uuid.UUID,
    trip_id: uuid.UUID,
) -> GroceryTrip:
    trip = get_grocery_trip(db, household_id, trip_id)
    if trip is None:
        raise GroceryTripNotFoundError("Grocery trip not found")
    return trip


def trip_totals(trip: GroceryTrip) -> tuple[int, Decimal]:
    lots = list(trip.lots)
    total = sum((lot.total_purchase_cost for lot in lots), Decimal("0"))
    return len(lots), total


def lot_read_extras(lot: InventoryLot) -> dict:
    return lot_expiration_fields(lot)


def count_trips(db: Session, household_id: uuid.UUID | None = None) -> int:
    statement = select(func.count()).select_from(GroceryTrip)
    if household_id is not None:
        statement = statement.where(GroceryTrip.household_id == household_id)
    return int(db.scalar(statement) or 0)
