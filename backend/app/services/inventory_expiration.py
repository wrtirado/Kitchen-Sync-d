from datetime import date, datetime, timedelta, timezone
from typing import Literal

from app.models import InventoryLot

USE_SOON_DAYS = 7

ExpirationStatus = Literal["expired", "expiring_soon", "ok", "no_expiration"]


def _today_utc() -> date:
    return datetime.now(timezone.utc).date()


def days_until_expiration(
    expiration_date: date | None,
    *,
    today: date | None = None,
) -> int | None:
    if expiration_date is None:
        return None
    current = today or _today_utc()
    return (expiration_date - current).days


def expiration_status(
    expiration_date: date | None,
    *,
    today: date | None = None,
    use_soon_days: int = USE_SOON_DAYS,
) -> ExpirationStatus:
    if expiration_date is None:
        return "no_expiration"
    current = today or _today_utc()
    if expiration_date < current:
        return "expired"
    if expiration_date <= current + timedelta(days=use_soon_days):
        return "expiring_soon"
    return "ok"


def lot_expiration_fields(
    lot: InventoryLot,
    *,
    today: date | None = None,
    use_soon_days: int = USE_SOON_DAYS,
) -> dict[str, ExpirationStatus | int | None]:
    status = expiration_status(
        lot.expiration_date,
        today=today,
        use_soon_days=use_soon_days,
    )
    return {
        "expiration_status": status,
        "days_until_expiration": days_until_expiration(
            lot.expiration_date,
            today=today,
        ),
    }
