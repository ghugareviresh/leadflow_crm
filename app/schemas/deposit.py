
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


DepositStatus = Literal["pending", "confirmed", "rejected"]


class DepositCreate(BaseModel):
    lead_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class DepositResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    amount: Decimal
    status: DepositStatus
    recorded_by: int
    confirmed_by: int | None
    confirmed_at: datetime | None
    created_at: datetime


class DepositStatusUpdate(BaseModel):
    status: Literal["confirmed", "rejected"]
