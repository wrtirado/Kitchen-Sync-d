from decimal import Decimal

from app.schemas.dashboard import (
    DashboardPeriod,
    DashboardPeriodMeta,
    DashboardResponse,
    MetricLabel,
)
from app.services.dashboard import ShoppingProjection, serialize_dashboard
from datetime import date


def test_serialize_never_emits_unlabeled_estimated_cash() -> None:
    meta = DashboardPeriodMeta(
        requested=DashboardPeriod.CURRENT,
        month_start=date(2026, 8, 1),
        month_end=date(2026, 8, 31),
        week_start=date(2026, 8, 10),
        week_end=date(2026, 8, 16),
    )
    payload = serialize_dashboard(
        meta=meta,
        inventory_value=Decimal("10"),
        purchases=Decimal("4"),
        consumed=Decimal("1"),
        waste=Decimal("0.5"),
        stocked_cost=Decimal("3"),
        shortfall_qty=Decimal("2"),
        shopping=ShoppingProjection(
            quantity=Decimal("2"),
            estimated_cash=Decimal("6"),
            lines=[],
        ),
        planned_meals=2,
        expiring=[],
    )
    assert isinstance(payload, DashboardResponse)
    dumped = payload.model_dump(mode="json")
    assert dumped["additional_shopping"]["cash_label"] == MetricLabel.ESTIMATED.value
    assert dumped["planned_meal_cost"]["label"] == MetricLabel.ESTIMATED.value
    assert dumped["purchases"]["label"] == MetricLabel.ACTUAL.value
    assert "dashboard_balance" not in dumped


def test_messages_helpers() -> None:
    from app.services.messages import QTY_POSITIVE, insufficient_available

    assert "greater than zero" in QTY_POSITIVE
    assert "Shortfall" in insufficient_available(Decimal("1.5"))
