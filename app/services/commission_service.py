
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.deposit import Deposit
from app.models.lead import Lead
from app.models.commission import Commission
from app.models.commission_rule import CommissionRule


def confirm_deposit(
    db: Session,
    deposit_id: int,
    admin_id: int
) -> Commission:
    """
    Confirm a pending deposit and generate its commission.

    Uses row locking and a database transaction to prevent
    duplicate commission records during concurrent requests.
    """

    try:
        # Lock deposit row.
        deposit = db.execute(
            select(Deposit)
            .where(Deposit.id == deposit_id)
            .with_for_update()
        ).scalar_one_or_none()

        if deposit is None:
            raise ValueError("Deposit not found.")

        # Return existing commission on repeated confirmation.
        if deposit.status == "confirmed":
            existing_commission = db.execute(
                select(Commission).where(
                    Commission.deposit_id == deposit.id
                )
            ).scalar_one_or_none()

            if existing_commission is None:
                raise ValueError(
                    "Deposit is confirmed, but its commission record is missing."
                )

            db.commit()
            return existing_commission

        if deposit.status != "pending":
            raise ValueError(
                "Only pending deposits can be confirmed."
            )

        # Lock associated lead.
        lead = db.execute(
            select(Lead)
            .where(Lead.id == deposit.lead_id)
            .with_for_update()
        ).scalar_one_or_none()

        if lead is None:
            raise ValueError("Associated lead not found.")

        if lead.status != "converted":
            raise ValueError(
                "Only deposits belonging to converted leads can be confirmed."
            )

        if lead.assigned_to is None:
            raise ValueError(
                "The lead must be assigned to an agent before confirmation."
            )

        # Lock active commission rules.
        rules = db.execute(
            select(CommissionRule)
            .where(CommissionRule.is_active.is_(True))
            .order_by(CommissionRule.min_amount)
            .with_for_update()
        ).scalars().all()

        amount = Decimal(deposit.amount)

        matching_rules = [
            rule for rule in rules
            if amount >= Decimal(rule.min_amount)
            and (
                rule.max_amount is None
                or amount <= Decimal(rule.max_amount)
            )
        ]

        if len(matching_rules) == 0:
            raise ValueError(
                "No active commission rule matches this deposit amount."
            )

        if len(matching_rules) > 1:
            raise ValueError(
                "Multiple active commission rules match this amount. "
                "Please correct the commission slabs."
            )

        rule = matching_rules[0]
        percentage = Decimal(rule.percentage)

        commission_amount = (
            amount * percentage / Decimal("100")
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        commission = Commission(
            deposit_id=deposit.id,
            agent_id=lead.assigned_to,
            rule_id=rule.id,
            deposit_amount=amount,
            percentage=percentage,
            commission_amount=commission_amount,
            rule_version=rule.version
        )

        deposit.status = "confirmed"
        deposit.confirmed_by = admin_id
        deposit.confirmed_at = datetime.now(timezone.utc)

        db.add(commission)
        db.flush()

        db.commit()
        db.refresh(commission)

        return commission

    except Exception:
        db.rollback()
        raise
