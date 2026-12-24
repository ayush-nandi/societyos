from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Society
from app.schemas import SocietyCreate, SocietyUpdate

from .base import commit_and_refresh, delete_and_commit, validate_pagination


def create_society(db: Session, society: SocietyCreate) -> Society:
    """Create and return a society, committing a successful write."""
    db_society = Society(**society.model_dump())
    try:
        db.add(db_society)
        return commit_and_refresh(db, db_society)
    except Exception:
        db.rollback()
        raise


def get_society(db: Session, society_id: int) -> Society | None:
    """Return a society by ID, or None when it does not exist."""
    return db.get(Society, society_id)


def list_societies(db: Session, skip: int = 0, limit: int = 100) -> list[Society]:
    """Return societies ordered by ID for pagination; negative values raise ValueError."""
    validate_pagination(skip, limit)
    statement = select(Society).order_by(Society.id).offset(skip).limit(limit)
    return list(db.scalars(statement).all())


def get_societies(db: Session, skip: int = 0, limit: int = 100) -> list[Society]:
    """Compatibility alias for list_societies."""
    return list_societies(db, skip, limit)


def update_society(
    db: Session,
    society_id: int,
    society: SocietyUpdate,
) -> Society | None:
    """Partially update a society and return it, or None if its ID is missing.

    Database errors are rolled back and propagated.
    """
    db_society = get_society(db, society_id)
    if db_society is None:
        return None

    for field, value in society.model_dump(exclude_unset=True).items():
        setattr(db_society, field, value)
    return commit_and_refresh(db, db_society)


def delete_society(db: Session, society_id: int) -> Society | None:
    """Delete a society if found; FK constraint failures roll back and propagate."""
    db_society = get_society(db, society_id)
    if db_society is None:
        return None

    return delete_and_commit(db, db_society)
