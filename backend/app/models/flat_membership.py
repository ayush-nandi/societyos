from enum import Enum

from sqlalchemy import ForeignKey, Enum as SQLEnum, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import relationship

from app.database import Base


class MembershipType(str, Enum):
    OWNER = "owner"
    RESIDENT = "resident"


class FlatMembership(Base):
    __tablename__ = "flat_memberships"

    __table_args__ = (
        UniqueConstraint("flat_id", "user_id", "membership_type"),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    flat_id: Mapped[int] = mapped_column(
        ForeignKey("flats.id"),
        nullable=False
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    membership_type: Mapped[MembershipType] = mapped_column(
        SQLEnum(
            MembershipType,
            values_callable=lambda enum: [
                item.value for item in enum
            ]
        ),
        nullable=False
    )

    user = relationship(
        "User",
        back_populates="memberships"
    )

    flat = relationship(
        "Flat",
        back_populates="memberships"
    )