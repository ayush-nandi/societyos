"""add society maintenance tasks

Revision ID: 8d9f36a1c204
Revises: 7cbd4e20b116
Create Date: 2026-12-24 19:33:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8d9f36a1c204"
down_revision: Union[str, None] = "7cbd4e20b116"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, None] = None


def upgrade() -> None:
    priority = sa.Enum("low", "normal", "high", name="taskpriority")
    task_status = sa.Enum(
        "pending",
        "in_progress",
        "completed",
        name="taskstatus",
    )
    op.create_table(
        "maintenance_tasks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("society_id", sa.Integer(), nullable=False),
        sa.Column("assigned_to_user_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("priority", priority, nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("status", task_status, nullable=False),
        sa.Column("completed_date", sa.Date(), nullable=True),
        sa.CheckConstraint(
            "(status = 'completed' AND completed_date IS NOT NULL) OR "
            "(status != 'completed' AND completed_date IS NULL)",
            name="ck_maintenance_task_completion_state",
        ),
        sa.ForeignKeyConstraint(["assigned_to_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["society_id"], ["societies.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_maintenance_tasks_id"),
        "maintenance_tasks",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_maintenance_tasks_id"), table_name="maintenance_tasks")
    op.drop_table("maintenance_tasks")
