from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import User
from app.schemas.household import HouseholdBudgetUpdate, HouseholdRead
from app.services.household_budget import get_budget, update_budget

router = APIRouter(prefix="/household", tags=["household"])


@router.get("/budget", response_model=HouseholdRead)
def get_household_budget(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HouseholdRead:
    return get_budget(db, current_user.household_id)


@router.patch("/budget", response_model=HouseholdRead)
def patch_household_budget(
    payload: HouseholdBudgetUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HouseholdRead:
    return update_budget(db, current_user.household_id, payload)
