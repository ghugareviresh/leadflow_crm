
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    func,
    true
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class CommissionRule(Base):
    __tablename__ = "commission_rules"

    __table_args__ = (
        CheckConstraint(
            "min_amount >= 0",
            name="check_rule_min_amount"
        ),
        CheckConstraint(
            "max_amount IS NULL OR max_amount > min_amount",
            name="check_rule_max_amount"
        ),
        CheckConstraint(
            "percentage >= 0 AND percentage <= 100",
            name="check_rule_percentage"
        ),
        CheckConstraint(
            "version >= 1",
            name="check_rule_version"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    min_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False
    )

    max_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )

    percentage: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), nullable=False
    )

    version: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=true(),
        nullable=False
    )

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

