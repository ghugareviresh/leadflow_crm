
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status
)
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies import get_current_active_user, require_roles
from app.models.deposit import Deposit
from app.models.lead import Lead
from app.models.user import User
from app.schemas.deposit import DepositCreate, DepositResponse
from app.schemas.commission import CommissionResponse
from app.services.commission_service import confirm_deposit


router = APIRouter(
    prefix="/deposits",
    tags=["Deposit Management"]
)


@router.post(
    "/",
    response_model=DepositResponse,
    status_code=status.HTTP_201_CREATED
)
def create_deposit(
    deposit_data: DepositCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "agent"))
):
    """Record a deposit against a converted lead."""

    lead = db.query(Lead).filter(
        Lead.id == deposit_data.lead_id
    ).first()

    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )

    if lead.status != "converted":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deposits can only be recorded for converted leads"
        )

    if current_user.role == "agent":
        if lead.assigned_to != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only record deposits for leads assigned to you"
            )

    deposit = Deposit(
        lead_id=lead.id,
        amount=deposit_data.amount,
        status="pending",
        recorded_by=current_user.id
    )

    try:
        db.add(deposit)
        db.commit()
        db.refresh(deposit)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to record deposit"
        )

    return deposit


@router.get(
    "/",
    response_model=list[DepositResponse]
)
def list_deposits(
    deposit_status: str | None = Query(
        default=None,
        pattern="^(pending|confirmed|rejected)$"
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Admins see all deposits; agents see deposits they recorded."""

    query = db.query(Deposit)

    if current_user.role == "agent":
        query = query.filter(
            Deposit.recorded_by == current_user.id
        )

    if deposit_status:
        query = query.filter(
            Deposit.status == deposit_status
        )

    return (
        query
        .order_by(Deposit.created_at.desc(), Deposit.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get(
    "/{deposit_id}",
    response_model=DepositResponse
)
def get_deposit(
    deposit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get one deposit subject to role-based access."""

    deposit = db.query(Deposit).filter(
        Deposit.id == deposit_id
    ).first()

    if not deposit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deposit not found"
        )

    if current_user.role == "agent":
        if deposit.recorded_by != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only access deposits you recorded"
            )

    return deposit


@router.post(
    "/{deposit_id}/confirm",
    response_model=CommissionResponse
)
def confirm_deposit_api(
    deposit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin"))
):
    """Admin confirms a pending deposit and generates commission."""

    try:
        commission = confirm_deposit(
            db=db,
            deposit_id=deposit_id,
            admin_id=current_user.id
        )

        return commission

    except ValueError as exc:
        message = str(exc)

        error_status = (
            status.HTTP_404_NOT_FOUND
            if message == "Deposit not found."
            else status.HTTP_400_BAD_REQUEST
        )

        raise HTTPException(
            status_code=error_status,
            detail=message
        )


@router.post(
    "/{deposit_id}/reject",
    response_model=DepositResponse
)
def reject_deposit(
    deposit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin"))
):
    """Admin rejects a pending deposit."""

    deposit = (
        db.query(Deposit)
        .filter(Deposit.id == deposit_id)
        .with_for_update()
        .first()
    )

    if not deposit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Deposit not found"
        )

    if deposit.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending deposits can be rejected"
        )

    deposit.status = "rejected"

    try:
        db.commit()
        db.refresh(deposit)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to reject deposit"
        )

    return deposit
