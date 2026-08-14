from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.dashboard import DashboardPeriod, DashboardResponse
from app.services.dashboard import get_dashboard
from app.services.messages import invalid_period


router = APIRouter(prefix="/dashboard", tags=["dashboard"])

_ALLOWED = {item.value for item in DashboardPeriod}


@router.get("", response_model=DashboardResponse)
def read_dashboard(
    period: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardResponse:
    requested = DashboardPeriod.CURRENT if period is None else period
    if requested not in _ALLOWED:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "field": "period",
                "message": invalid_period(str(period)),
                "code": "invalid_period",
            },
        )
    resolved = DashboardPeriod(requested)
    return get_dashboard(db, current_user.household_id, period=resolved)
