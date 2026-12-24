from datetime import date
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    CheckConstraint,
    Date,
    Enum as SQLEnum,
    ForeignKey,
    Numeric,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PaymentStatus(str, Enum):
    UNPAID = "unpaid"
    PAID = "paid"


class MaintenanceBill(Base):
    __tablename__ = "maintenance_bills"

    __table_args__ = (
        UniqueConstraint(
            "flat_id",
            "billing_month",
            name="uq_maintenance_bill_flat_month",
        ),
        CheckConstraint("amount > 0", name="ck_maintenance_bill_positive_amount"),
        CheckConstraint(
            "(payment_status = 'unpaid' AND payment_date IS NULL) OR "
            "(payment_status = 'paid' AND payment_date IS NOT NULL)",
            name="ck_maintenance_bill_payment_state",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    flat_id: Mapped[int] = mapped_column(
        ForeignKey("flats.id"),
        nullable=False,
    )
    billing_month: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_status: Mapped[PaymentStatus] = mapped_column(
        SQLEnum(
            PaymentStatus,
            values_callable=lambda enum: [item.value for item in enum],
            name="paymentstatus",
        ),
        default=PaymentStatus.UNPAID,
        nullable=False,
    )
    payment_date: Mapped[date | None] = mapped_column(Date, nullable=True)
