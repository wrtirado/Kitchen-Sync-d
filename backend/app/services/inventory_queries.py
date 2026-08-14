from datetime import date, datetime, timedelta, timezone
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import InventoryLot, InventoryTransaction
from app.services.inventory_expiration import USE_SOON_DAYS


def _today_utc() -> date:
    return datetime.now(timezone.utc).date()


def list_lots_for_item(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
) -> list[InventoryLot]:
    statement = (
        select(InventoryLot)
        .options(joinedload(InventoryLot.storage_location))
        .where(
            InventoryLot.household_id == household_id,
            InventoryLot.food_item_id == food_item_id,
        )
        .order_by(
            InventoryLot.purchase_date.asc(),
            InventoryLot.created_at.asc(),
            InventoryLot.id.asc(),
        )
    )
    return list(db.scalars(statement).unique().all())


def list_transactions_for_item(
    db: Session,
    household_id: uuid.UUID,
    food_item_id: uuid.UUID,
    *,
    transaction_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[InventoryTransaction], int]:
    filters = [
        InventoryTransaction.household_id == household_id,
        InventoryTransaction.food_item_id == food_item_id,
    ]
    if transaction_type:
        filters.append(InventoryTransaction.transaction_type == transaction_type)

    total = db.scalar(
        select(func.count()).select_from(InventoryTransaction).where(*filters)
    ) or 0
    statement = (
        select(InventoryTransaction)
        .where(*filters)
        .order_by(
            InventoryTransaction.created_at.desc(),
            InventoryTransaction.id.desc(),
        )
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(statement).all()), int(total)


def list_expiring_soon_lots(
    db: Session,
    household_id: uuid.UUID,
    *,
    use_soon_days: int = USE_SOON_DAYS,
) -> list[InventoryLot]:
    cutoff = _today_utc() + timedelta(days=use_soon_days)
    statement = (
        select(InventoryLot)
        .options(
            joinedload(InventoryLot.food_item),
            joinedload(InventoryLot.storage_location),
        )
        .where(
            InventoryLot.household_id == household_id,
            InventoryLot.remaining_quantity > 0,
            InventoryLot.expiration_date.is_not(None),
            InventoryLot.expiration_date <= cutoff,
        )
        .order_by(InventoryLot.expiration_date.asc(), InventoryLot.id.asc())
    )
    return list(db.scalars(statement).unique().all())
