from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.orm import relationship

from app.database import Base


class Block(Base):
    __tablename__ = "blocks"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    society_id: Mapped[int] = mapped_column(
        ForeignKey("societies.id"),
        nullable=False
    )

    society = relationship(
        "Society",
        back_populates="blocks"
    )

    flats = relationship(
        "Flat",
        back_populates="block"
    )