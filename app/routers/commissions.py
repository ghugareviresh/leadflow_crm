
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status
)
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies import get_current_active_user
from app.models.commission import Commission
from app.models.user import User
from app.schemas.commission import CommissionResponse


router = APIRouter(
    prefix="/commissions",
    tags=["Commission Management"]
)


@router.get(
    "/",
    response_model=list[CommissionResponse]
)
def list_commissions(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Admins can view all commissions.
    Agents can view only their own commissions.
    """

    query = db.query(Commission)

    if current_user.role == "agent":
        query = query.filter(
            Commission.agent_id == current_user.id
        )

    return (
        query
        .order_by(
            Commission.created_at.desc(),
            Commission.id.desc()
        )
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get(
    "/my",
    response_model=list[CommissionResponse]
)
def my_commissions(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get commissions belonging to the logged-in agent."""

    return (
        db.query(Commission)
        .filter(
            Commission.agent_id == current_user.id
        )
        .order_by(
            Commission.created_at.desc(),
            Commission.id.desc()
        )
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get(
    "/{commission_id}",
    response_model=CommissionResponse
)
def get_commission(
    commission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get an individual commission with access control."""

    commission = (
        db.query(Commission)
        .filter(Commission.id == commission_id)
        .first()
    )

    if commission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Commission not found"
        )

    if (
        current_user.role == "agent"
        and commission.agent_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own commissions"
        )

    return commission
