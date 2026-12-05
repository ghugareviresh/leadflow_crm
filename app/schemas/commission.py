
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class CommissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    deposit_id: int
    agent_id: int
    rule_id: int
    deposit_amount: Decimal
    percentage: Decimal
    commission_amount: Decimal
    rule_version: int
    created_at: datetime
