
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


LeadStatus = Literal[
    "new",
    "contacted",
    "qualified",
    "converted",
    "lost"
]


class LeadCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=150)
    email: EmailStr | None = None
    phone: str = Field(min_length=5, max_length=30)
    company_name: str | None = Field(default=None, max_length=200)
    source: str | None = Field(default=None, max_length=100)
    status: LeadStatus = "new"
    notes: str | None = None
    assigned_to: int | None = None


class LeadUpdate(BaseModel):
    customer_name: str | None = Field(default=None, min_length=2, max_length=150)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=5, max_length=30)
    company_name: str | None = Field(default=None, max_length=200)
    source: str | None = Field(default=None, max_length=100)
    status: LeadStatus | None = None
    notes: str | None = None
    assigned_to: int | None = None


class LeadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    email: EmailStr | None
    phone: str
    company_name: str | None
    source: str | None
    status: str
    notes: str | None
    assigned_to: int | None

    # Actual assigned agent's name
    assigned_agent_name: str | None = None

    created_by: int
    created_at: datetime
    updated_at: datetime
