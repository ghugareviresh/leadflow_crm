
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.lead import Lead
from app.models.deposit import Deposit
from app.models.commission import Commission


def get_dashboard_summary(
    db: Session,
    current_user: User
) -> dict:

    # Agents can see only their assigned leads.
    lead_query = db.query(Lead)

    if current_user.role == "agent":
        lead_query = lead_query.filter(
            Lead.assigned_to == current_user.id
        )

    lead_counts = {
        status: lead_query.filter(
            Lead.status == status
        ).count()
        for status in [
            "new",
            "contacted",
            "qualified",
            "converted",
            "lost"
        ]
    }

    total_leads = sum(lead_counts.values())

    # Agents see deposits recorded by themselves.
    deposit_query = db.query(Deposit)

    if current_user.role == "agent":
        deposit_query = deposit_query.filter(
            Deposit.recorded_by == current_user.id
        )

    total_deposits = deposit_query.count()

    pending_deposits = deposit_query.filter(
        Deposit.status == "pending"
    ).count()

    confirmed_deposits = deposit_query.filter(
        Deposit.status == "confirmed"
    ).count()

    rejected_deposits = deposit_query.filter(
        Deposit.status == "rejected"
    ).count()

    confirmed_amount = (
        deposit_query
        .filter(Deposit.status == "confirmed")
        .with_entities(
            func.coalesce(
                func.sum(Deposit.amount),
                0
            )
        )
        .scalar()
    )

    # Agents see only their own generated commissions.
    commission_query = db.query(Commission)

    if current_user.role == "agent":
        commission_query = commission_query.filter(
            Commission.agent_id == current_user.id
        )

    total_commission = (
        commission_query
        .with_entities(
            func.coalesce(
                func.sum(Commission.commission_amount),
                0
            )
        )
        .scalar()
    )

    return {
        "total_leads": total_leads,
        "new_leads": lead_counts["new"],
        "contacted_leads": lead_counts["contacted"],
        "qualified_leads": lead_counts["qualified"],
        "converted_leads": lead_counts["converted"],
        "lost_leads": lead_counts["lost"],

        "total_deposits": total_deposits,
        "pending_deposits": pending_deposits,
        "confirmed_deposits": confirmed_deposits,
        "rejected_deposits": rejected_deposits,

        "confirmed_deposit_amount": Decimal(
            str(confirmed_amount)
        ),
        "total_commission": Decimal(
            str(total_commission)
        )
    }


def get_agent_performance(
    db: Session,
    agent_id: int
) -> dict | None:

    agent = db.query(User).filter(
        User.id == agent_id,
        User.role == "agent"
    ).first()

    if agent is None:
        return None

    leads_assigned = db.query(Lead).filter(
        Lead.assigned_to == agent_id
    ).count()

    converted_leads = db.query(Lead).filter(
        Lead.assigned_to == agent_id,
        Lead.status == "converted"
    ).count()

    confirmed_deposits = db.query(Commission).filter(
        Commission.agent_id == agent_id
    ).count()

    confirmed_amount = (
        db.query(
            func.coalesce(
                func.sum(Commission.deposit_amount),
                0
            )
        )
        .filter(Commission.agent_id == agent_id)
        .scalar()
    )

    total_commission = (
        db.query(
            func.coalesce(
                func.sum(Commission.commission_amount),
                0
            )
        )
        .filter(Commission.agent_id == agent_id)
        .scalar()
    )

    return {
        "agent_id": agent.id,
        "agent_name": agent.full_name,
        "leads_assigned": leads_assigned,
        "converted_leads": converted_leads,
        "confirmed_deposits": confirmed_deposits,
        "confirmed_deposit_amount": Decimal(
            str(confirmed_amount)
        ),
        "total_commission": Decimal(
            str(total_commission)
        )
    }


def get_lead_status_report(
    db: Session,
    current_user: User
) -> dict:

    query = db.query(Lead)

    if current_user.role == "agent":
        query = query.filter(
            Lead.assigned_to == current_user.id
        )

    counts = {
        status: query.filter(
            Lead.status == status
        ).count()
        for status in [
            "new",
            "contacted",
            "qualified",
            "converted",
            "lost"
        ]
    }

    return {
        **counts,
        "total": sum(counts.values())
    }
