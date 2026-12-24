from datetime import date
from enum import Enum

from sqlalchemy import CheckConstraint, Date, Enum as SQLEnum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TaskPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class MaintenanceTask(Base):
    __tablename__ = "maintenance_tasks"

    __table_args__ = (
        CheckConstraint(
            "(status = 'completed' AND completed_date IS NOT NULL) OR "
            "(status != 'completed' AND completed_date IS NULL)",
            name="ck_maintenance_task_completion_state",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    society_id: Mapped[int] = mapped_column(
        ForeignKey("societies.id"),
        nullable=False,
    )
    assigned_to_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[TaskPriority] = mapped_column(
        SQLEnum(
            TaskPriority,
            values_callable=lambda enum: [item.value for item in enum],
            name="taskpriority",
        ),
        default=TaskPriority.NORMAL,
        nullable=False,
    )
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[TaskStatus] = mapped_column(
        SQLEnum(
            TaskStatus,
            values_callable=lambda enum: [item.value for item in enum],
            name="taskstatus",
        ),
        default=TaskStatus.PENDING,
        nullable=False,
    )
    completed_date: Mapped[date | None] = mapped_column(Date, nullable=True)
