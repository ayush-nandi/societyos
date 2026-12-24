from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models import ComplaintStatus, FlatStatus
from app.schemas.community import CommunityEventRead


class SocietyDashboardRead(BaseModel):
    """Billing fields cover all months; upcoming_events contains the next five."""

    model_config = ConfigDict(extra="forbid")

    society_id: int = Field(gt=0)
    total_blocks: int = Field(ge=0)
    total_flats: int = Field(ge=0)
    flat_counts_by_status: dict[FlatStatus, int]
    distinct_resident_count: int = Field(ge=0)
    distinct_owner_count: int = Field(ge=0)
    paid_bill_count: int = Field(ge=0)
    unpaid_bill_count: int = Field(ge=0)
    outstanding_dues: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    billing_period_scope: Literal["all_months"] = "all_months"
    complaint_counts_by_status: dict[ComplaintStatus, int]
    pending_task_count: int = Field(ge=0)
    completed_task_count: int = Field(ge=0)
    upcoming_events: list[CommunityEventRead]
