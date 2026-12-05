
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class DashboardSummary(BaseModel):
    total_leads: int
    new_leads: int
    contacted_leads: int
    qualified_leads: int
    converted_leads: int
    lost_leads: int

    total_deposits: int
    pending_deposits: int
    confirmed_deposits: int
    rejected_deposits: int

    confirmed_deposit_amount: Decimal
    total_commission: Decimal


class AgentPerformance(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    agent_id: int
    agent_name: str
    leads_assigned: int
    converted_leads: int
    confirmed_deposits: int
    confirmed_deposit_amount: Decimal
    total_commission: Decimal


class LeadStatusReport(BaseModel):
    new: int
    contacted: int
    qualified: int
    converted: int
    lost: int
    total: int
