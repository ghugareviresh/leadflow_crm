
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    DateTime, ForeignKey, Integer,
    Numeric, UniqueConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Commission(Base):
    __tablename__ = "commissions"

    __table_args__ = (
        UniqueConstraint(
            "deposit_id",
            name="uq_commission_deposit"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    deposit_id: Mapped[int] = mapped_column(
        ForeignKey("deposits.id", ondelete="RESTRICT"),
        nullable=False
    )

    agent_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    rule_id: Mapped[int] = mapped_column(
        ForeignKey("commission_rules.id", ondelete="RESTRICT"),
        nullable=False
    )

    deposit_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )

    percentage: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    commission_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )

    rule_version: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
