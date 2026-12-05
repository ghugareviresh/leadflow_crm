
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.dependencies import require_roles
from app.models.commission_rule import CommissionRule
from app.models.user import User
from app.schemas.commission_rule import (
    CommissionRuleSetCreate,
    CommissionRuleResponse
)


router = APIRouter(
    prefix="/commission-rules",
    tags=["Commission Rule Management"]
)


@router.get(
    "/",
    response_model=list[CommissionRuleResponse]
)
def list_commission_rules(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin"))
):
    """Admin can view all commission rules, including historical versions."""

    return (
        db.query(CommissionRule)
        .order_by(
            CommissionRule.version.desc(),
            CommissionRule.min_amount.asc()
        )
        .all()
    )


@router.get(
    "/active",
    response_model=list[CommissionRuleResponse]
)
def get_active_commission_rules(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin"))
):
    """Get the currently active commission slabs."""

    return (
        db.query(CommissionRule)
        .filter(CommissionRule.is_active.is_(True))
        .order_by(CommissionRule.min_amount.asc())
        .all()
    )


@router.post(
    "/",
    response_model=list[CommissionRuleResponse],
    status_code=status.HTTP_201_CREATED
)
def publish_commission_rules(
    rule_data: CommissionRuleSetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin"))
):
    """Publish a complete new commission rule set."""

    try:
        # Lock existing rule rows to serialize rule publishing.
        db.query(CommissionRule).with_for_update().all()

        # Version must increase across all historical rule sets.
        latest_version = (
            db.query(func.max(CommissionRule.version))
            .scalar()
        )

        new_version = (
            (latest_version or 0) + 1
        )

        # Deactivate all previously active rules.
        db.query(CommissionRule).filter(
            CommissionRule.is_active.is_(True)
        ).update(
            {CommissionRule.is_active: False},
            synchronize_session=False
        )

        # Create the complete new rule set.
        new_rules = []

        for slab in rule_data.rules:
            rule = CommissionRule(
                min_amount=slab.min_amount,
                max_amount=slab.max_amount,
                percentage=slab.percentage,
                version=new_version,
                is_active=True,
                created_by=current_user.id
            )

            new_rules.append(rule)

        db.add_all(new_rules)
        db.flush()

        db.commit()

        for rule in new_rules:
            db.refresh(rule)

        return new_rules

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to publish commission rules."
        )
