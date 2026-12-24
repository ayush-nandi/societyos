from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator, FutureDate

from app.models.maintenance_task import TaskPriority, TaskStatus


TaskTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=150),
]
TaskDescription = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]


class MaintenanceTaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    society_id: int = Field(gt=0)
    assigned_to_user_id: int | None = Field(default=None, gt=0)
    title: TaskTitle
    description: TaskDescription
    priority: TaskPriority = TaskPriority.NORMAL
    due_date: FutureDate
    status: TaskStatus = TaskStatus.PENDING


class MaintenanceTaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int = Field(gt=0)
    society_id: int = Field(gt=0)
    assigned_to_user_id: int | None = Field(default=None, gt=0)
    title: TaskTitle
    description: TaskDescription
    priority: TaskPriority
    due_date: date
    status: TaskStatus
    completed_date: date | None


class MaintenanceTaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assigned_to_user_id: int | None = Field(default=None, gt=0)
    title: TaskTitle | None = None
    description: TaskDescription | None = None
    priority: TaskPriority | None = None
    due_date: FutureDate | None = None
    status: TaskStatus | None = None

    @model_validator(mode="after")
    def reject_null_required_fields(self) -> "MaintenanceTaskUpdate":
        null_fields = [
            field
            for field in ("title", "description", "priority", "due_date", "status")
            if field in self.model_fields_set and getattr(self, field) is None
        ]
        if null_fields:
            raise ValueError(f"Fields cannot be null: {', '.join(null_fields)}")
        return self
