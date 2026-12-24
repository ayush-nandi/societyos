from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from app.models.bill import PaymentStatus


def _require_first_day(value: date) -> date:
    if value.day != 1:
        raise ValueError("billing_month must be the first day of a month")
    return value


BillingMonth = Annotated[date, AfterValidator(_require_first_day)]


class MaintenanceBillCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flat_id: int = Field(gt=0)
    billing_month: BillingMonth
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    payment_status: PaymentStatus = PaymentStatus.UNPAID

    @model_validator(mode="after")
    def new_bills_must_be_unpaid(self) -> "MaintenanceBillCreate":
        if self.payment_status is not PaymentStatus.UNPAID:
            raise ValueError("New bills must be unpaid; use the payment endpoint.")
        return self


class MaintenanceBillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int = Field(gt=0)
    flat_id: int = Field(gt=0)
    billing_month: date
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    payment_status: PaymentStatus
    payment_date: date | None


class OutstandingDuesRead(BaseModel):
    model_config = ConfigDict(extra="forbid")

    society_id: int = Field(gt=0)
    outstanding_amount: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
