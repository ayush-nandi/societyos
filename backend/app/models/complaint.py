from enum import Enum

from sqlalchemy import Enum as SQLEnum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ComplaintCategory(str, Enum):
    PLUMBING = "plumbing"
    ELECTRICAL = "electrical"
    CLEANLINESS = "cleanliness"
    SECURITY = "security"
    OTHER = "other"


class ComplaintPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class ComplaintStatus(str, Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    society_id: Mapped[int] = mapped_column(
        ForeignKey("societies.id"),
        nullable=False,
    )
    submitted_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[ComplaintCategory] = mapped_column(
        SQLEnum(
            ComplaintCategory,
            values_callable=lambda enum: [item.value for item in enum],
            name="complaintcategory",
        ),
        nullable=False,
    )
    priority: Mapped[ComplaintPriority] = mapped_column(
        SQLEnum(
            ComplaintPriority,
            values_callable=lambda enum: [item.value for item in enum],
            name="complaintpriority",
        ),
        default=ComplaintPriority.NORMAL,
        nullable=False,
    )
    status: Mapped[ComplaintStatus] = mapped_column(
        SQLEnum(
            ComplaintStatus,
            values_callable=lambda enum: [item.value for item in enum],
            name="complaintstatus",
        ),
        default=ComplaintStatus.OPEN,
        nullable=False,
    )
