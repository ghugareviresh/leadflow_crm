
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies import get_current_active_user
from app.models.user import User
from app.schemas.report import (
    DashboardSummary,
    AgentPerformance,
    LeadStatusReport
)
from app.services.report_service import (
    get_dashboard_summary,
    get_agent_performance,
    get_lead_status_report
)


router = APIRouter(
    prefix="/reports",
    tags=["Dashboard & Reports"]
)


@router.get(
    "/dashboard",
    response_model=DashboardSummary
)
def dashboard_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get dashboard statistics based on the logged-in user's role."""

    return get_dashboard_summary(
        db=db,
        current_user=current_user
    )


@router.get(
    "/lead-status",
    response_model=LeadStatusReport
)
def lead_status_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get lead status breakdown."""

    return get_lead_status_report(
        db=db,
        current_user=current_user
    )


@router.get(
    "/agents/{agent_id}",
    response_model=AgentPerformance
)
def agent_performance_report(
    agent_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Admin can view any agent's performance.
    Agents can view only their own performance.
    """

    if (
        current_user.role == "agent"
        and current_user.id != agent_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own performance"
        )

    performance = get_agent_performance(
        db=db,
        agent_id=agent_id
    )

    if performance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found"
        )

    return performance
