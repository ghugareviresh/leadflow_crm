
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status as http_status
)
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.lead import Lead
from app.models.user import User
from app.dependencies import get_current_active_user, require_roles
from app.schemas.lead import LeadCreate, LeadUpdate, LeadResponse, LeadStatus


router = APIRouter(
    prefix="/leads",
    tags=["Lead Management"]
)


def validate_agent_assignment(
    db: Session,
    agent_id: int | None
):
    """Ensure an assigned user is an active Sales Agent."""

    if agent_id is None:
        return

    agent = db.query(User).filter(
        User.id == agent_id
    ).first()

    if not agent:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Assigned user not found"
        )

    if agent.role != "agent":
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="Leads can only be assigned to Sales Agents"
        )

    if not agent.is_active:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign leads to an inactive Sales Agent"
        )


def get_accessible_lead(
    lead_id: int,
    db: Session,
    current_user: User
) -> Lead:
    """Return a lead only if the current user can access it."""

    lead = db.query(Lead).filter(
        Lead.id == lead_id
    ).first()

    if not lead:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Lead not found"
        )

    if current_user.role == "agent":
        if lead.assigned_to != current_user.id:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="You can only access leads assigned to you"
            )

    return lead


def lead_response_data(
    db: Session,
    lead: Lead
) -> dict:
    """Return lead fields together with the assigned agent's name."""

    agent_name = None

    if lead.assigned_to is not None:
        agent_name = db.query(User.full_name).filter(
            User.id == lead.assigned_to
        ).scalar()

    return {
        "id": lead.id,
        "customer_name": lead.customer_name,
        "email": lead.email,
        "phone": lead.phone,
        "company_name": lead.company_name,
        "source": lead.source,
        "status": lead.status,
        "notes": lead.notes,
        "assigned_to": lead.assigned_to,
        "assigned_agent_name": agent_name,
        "created_by": lead.created_by,
        "created_at": lead.created_at,
        "updated_at": lead.updated_at
    }


@router.post(
    "/",
    response_model=LeadResponse,
    status_code=http_status.HTTP_201_CREATED
)
def create_lead(
    lead_data: LeadCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin"))
):
    """Create a lead and optionally assign it to an agent."""

    validate_agent_assignment(db, lead_data.assigned_to)

    lead = Lead(
        customer_name=lead_data.customer_name.strip(),
        email=str(lead_data.email).lower() if lead_data.email else None,
        phone=lead_data.phone.strip(),
        company_name=lead_data.company_name,
        source=lead_data.source,
        status=lead_data.status,
        notes=lead_data.notes,
        assigned_to=lead_data.assigned_to,
        created_by=current_user.id
    )

    try:
        db.add(lead)
        db.commit()
        db.refresh(lead)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create lead"
        )

    return lead_response_data(db, lead)


@router.get("/", response_model=list[LeadResponse])
def list_leads(
    status: LeadStatus | None = Query(default=None),
    search: str | None = Query(default=None, min_length=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Admins see all leads; agents see only their assigned leads."""

    query = db.query(
        Lead,
        User.full_name.label("assigned_agent_name")
    ).outerjoin(
        User,
        Lead.assigned_to == User.id
    )

    if current_user.role == "agent":
        query = query.filter(
            Lead.assigned_to == current_user.id
        )

    if status:
        query = query.filter(
            Lead.status == status
        )

    if search:
        search_term = f"%{search.strip()}%"

        query = query.filter(
            or_(
                Lead.customer_name.ilike(search_term),
                Lead.company_name.ilike(search_term),
                Lead.email.ilike(search_term),
                Lead.phone.ilike(search_term)
            )
        )

    results = (
        query
        .order_by(Lead.created_at.desc(), Lead.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    response = []

    for lead, agent_name in results:
        data = lead_response_data(db, lead)
        data["assigned_agent_name"] = agent_name
        response.append(data)

    return response


@router.get("/{lead_id}", response_model=LeadResponse)
def get_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get one lead, subject to role-based access."""

    lead = get_accessible_lead(
        lead_id,
        db,
        current_user
    )

    return lead_response_data(db, lead)


@router.patch("/{lead_id}", response_model=LeadResponse)
def update_lead(
    lead_id: int,
    lead_data: LeadUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Update a lead. Agents can update only their assigned leads."""

    lead = get_accessible_lead(
        lead_id,
        db,
        current_user
    )

    updates = lead_data.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="No update fields provided"
        )

    if "customer_name" in updates:
        if updates["customer_name"] is None:
            raise HTTPException(
                status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Customer name cannot be null"
            )

        updates["customer_name"] = updates["customer_name"].strip()

    if "phone" in updates:
        if updates["phone"] is None:
            raise HTTPException(
                status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Phone cannot be null"
            )

        updates["phone"] = updates["phone"].strip()

    # Agents cannot assign or reassign leads.
    if current_user.role == "agent" and "assigned_to" in updates:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="Only Admins can assign or reassign leads"
        )

    # Validate assignment changes made by an Admin.
    if current_user.role == "admin" and "assigned_to" in updates:
        validate_agent_assignment(
            db,
            updates["assigned_to"]
        )

    if "email" in updates and updates["email"] is not None:
        updates["email"] = str(updates["email"]).lower()

    for field, value in updates.items():
        setattr(lead, field, value)

    try:
        db.commit()
        db.refresh(lead)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update lead"
        )

    return lead_response_data(db, lead)
