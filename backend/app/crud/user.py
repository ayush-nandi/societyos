from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import UserUpdate

from .base import commit_and_refresh, validate_pagination


def get_user(db: Session, user_id: int) -> User | None:
    """Return a user by ID, or None when the record does not exist."""
    return db.get(User, user_id)


def get_user_by_email(db: Session, email: str) -> User | None:
    """Return a user by email, or None when no matching record exists."""
    statement = select(User).where(User.email == email)
    return db.scalars(statement).first()


def list_users(db: Session, skip: int = 0, limit: int = 100) -> list[User]:
    """Return users ordered by ID for pagination."""
    validate_pagination(skip, limit)
    statement = select(User).order_by(User.id).offset(skip).limit(limit)
    return list(db.scalars(statement).all())


def update_user(db: Session, user_id: int, user: UserUpdate) -> User | None:
    """Apply permitted profile fields, preserving explicit phone=null updates."""
    db_user = get_user(db, user_id)
    if db_user is None:
        return None

    for field, value in user.model_dump(exclude_unset=True).items():
        setattr(db_user, field, value)
    return commit_and_refresh(db, db_user)
