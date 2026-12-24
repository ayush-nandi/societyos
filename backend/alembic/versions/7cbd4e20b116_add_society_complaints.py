"""add society complaints

Revision ID: 7cbd4e20b116
Revises: 6b6f2d1a0c01
Create Date: 2026-12-24 19:32:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7cbd4e20b116"
down_revision: Union[str, None] = "6b6f2d1a0c01"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, None] = None


def upgrade() -> None:
    category = sa.Enum(
        "plumbing",
        "electrical",
        "cleanliness",
        "security",
        "other",
        name="complaintcategory",
    )
    priority = sa.Enum("low", "normal", "high", name="complaintpriority")
    complaint_status = sa.Enum(
        "open",
        "in_progress",
        "resolved",
        name="complaintstatus",
    )
    op.create_table(
        "complaints",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("society_id", sa.Integer(), nullable=False),
        sa.Column("submitted_by_user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", category, nullable=False),
        sa.Column("priority", priority, nullable=False),
        sa.Column("status", complaint_status, nullable=False),
        sa.ForeignKeyConstraint(["society_id"], ["societies.id"]),
        sa.ForeignKeyConstraint(["submitted_by_user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_complaints_id"), "complaints", ["id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_complaints_id"), table_name="complaints")
    op.drop_table("complaints")
