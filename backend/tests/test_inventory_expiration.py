from datetime import date, timedelta

from app.services.inventory_expiration import (
    days_until_expiration,
    expiration_status,
)


def test_expiration_status_boundaries() -> None:
    today = date(2026, 8, 14)
    assert expiration_status(None, today=today) == "no_expiration"
    assert days_until_expiration(None, today=today) is None
    assert expiration_status(today, today=today) == "expiring_soon"
    assert days_until_expiration(today, today=today) == 0
    assert expiration_status(today - timedelta(days=1), today=today) == "expired"
    assert expiration_status(today + timedelta(days=7), today=today) == "expiring_soon"
    assert expiration_status(today + timedelta(days=8), today=today) == "ok"
    assert (
        expiration_status(
            today + timedelta(days=3),
            today=today,
            use_soon_days=2,
        )
        == "ok"
    )
