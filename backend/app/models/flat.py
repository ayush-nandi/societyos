from enum import Enum

from sqlalchemy import String, ForeignKey, Enum as SQLEnum, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import relationship

from app.database import Base


class FlatStatus(str, Enum):
    OCCUPIED = "occupied"
    RENTED = "rented"
    EMPTY = "empty"


class Flat(Base):
    __tablename__ = "flats"

    __table_args__ = (
        UniqueConstraint("block_id", "flat_number"),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    flat_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    block_id: Mapped[int] = mapped_column(
        ForeignKey("blocks.id"),
        nullable=False
    )

    status: Mapped[FlatStatus] = mapped_column(
        SQLEnum(
            FlatStatus,
            values_callable=lambda enum: [item.value for item in enum]
        ),
        default=FlatStatus.EMPTY,
        nullable=False
    )

    block = relationship(
        "Block",
        back_populates="flats"
    )

    memberships = relationship(
        "FlatMembership",
        back_populates="flat"
    )