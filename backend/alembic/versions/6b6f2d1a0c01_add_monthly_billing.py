"""add monthly maintenance billing

Revision ID: 6b6f2d1a0c01
Revises: 14834e435a0c
Create Date: 2026-12-24 19:31:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6b6f2d1a0c01"
down_revision: Union[str, None] = "14834e435a0c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    payment_status = sa.Enum("unpaid", "paid", name="paymentstatus")
    op.create_table(
        "maintenance_bills",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("flat_id", sa.Integer(), nullable=False),
        sa.Column("billing_month", sa.Date(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("payment_status", payment_status, nullable=False),
        sa.Column("payment_date", sa.Date(), nullable=True),
        sa.CheckConstraint(
            "amount > 0",
            name="ck_maintenance_bill_positive_amount",
        ),
        sa.CheckConstraint(
            "(payment_status = 'unpaid' AND payment_date IS NULL) OR "
            "(payment_status = 'paid' AND payment_date IS NOT NULL)",
            name="ck_maintenance_bill_payment_state",
        ),
        sa.ForeignKeyConstraint(["flat_id"], ["flats.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "flat_id",
            "billing_month",
            name="uq_maintenance_bill_flat_month",
        ),
    )
    op.create_index(
        op.f("ix_maintenance_bills_id"),
        "maintenance_bills",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_maintenance_bills_id"), table_name="maintenance_bills")
    op.drop_table("maintenance_bills")
