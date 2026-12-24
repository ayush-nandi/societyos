from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app import crud
from app.dependencies import get_db
from app.schemas import SocietyDashboardRead

router = APIRouter(tags=["Dashboard"])


@router.get(
    "/api/societies/{society_id}/dashboard",
    response_model=SocietyDashboardRead,
)
def get_society_dashboard(
    society_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> SocietyDashboardRead:
    """Return read-only dashboard statistics for a single society.

    Billing counts and ``outstanding_dues`` cover all billing months
    (``billing_period_scope="all_months"``). ``pending_task_count`` counts
    ``pending`` tasks and ``completed_task_count`` counts ``completed`` tasks
    (excluding ``in_progress``). ``upcoming_events`` returns up to the next
    five events with ``start_time >= current UTC time`` in chronological order.
    """
    dashboard = crud.get_society_dashboard(db, society_id)
    if dashboard is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Society not found.",
        )
    return dashboard
