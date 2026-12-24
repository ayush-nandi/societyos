from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.models.complaint import (
    ComplaintCategory,
    ComplaintPriority,
    ComplaintStatus,
)


ComplaintTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=150),
]
ComplaintDescription = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]


class ComplaintCreate(BaseModel):
    """Categories: plumbing, electrical, cleanliness, security, and other."""

    model_config = ConfigDict(extra="forbid")

    society_id: int = Field(gt=0)
    submitted_by_user_id: int = Field(gt=0)
    title: ComplaintTitle
    description: ComplaintDescription
    category: ComplaintCategory
    priority: ComplaintPriority = ComplaintPriority.NORMAL


class ComplaintRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int = Field(gt=0)
    society_id: int = Field(gt=0)
    submitted_by_user_id: int = Field(gt=0)
    title: ComplaintTitle
    description: ComplaintDescription
    category: ComplaintCategory
    priority: ComplaintPriority
    status: ComplaintStatus


class ComplaintUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ComplaintStatus | None = None

    @model_validator(mode="after")
    def reject_null_status(self) -> "ComplaintUpdate":
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("status cannot be null")
        return self
