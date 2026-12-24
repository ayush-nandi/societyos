from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Block, Flat
from app.schemas import FlatCreate, FlatUpdate

from .base import commit_and_refresh, delete_and_commit, validate_pagination


def create_flat(db: Session, flat: FlatCreate) -> Flat | None:
    """Create a flat under an existing block, or return None if block is missing."""
    if db.get(Block, flat.block_id) is None:
        return None
    db_flat = Flat(**flat.model_dump())
    try:
        db.add(db_flat)
        return commit_and_refresh(db, db_flat)
    except Exception:
        db.rollback()
        raise


def get_flat(db: Session, flat_id: int) -> Flat | None:
    return db.get(Flat, flat_id)


def list_flats(db: Session, skip: int = 0, limit: int = 100) -> list[Flat]:
    """Return flats ordered by ID for pagination."""
    validate_pagination(skip, limit)
    statement = select(Flat).order_by(Flat.id).offset(skip).limit(limit)
    return list(db.scalars(statement).all())


def list_flats_by_block(
    db: Session,
    block_id: int,
    skip: int = 0,
    limit: int = 100,
) -> list[Flat]:
    """Return flats in a block ordered by ID."""
    validate_pagination(skip, limit)
    statement = (
        select(Flat)
        .where(Flat.block_id == block_id)
        .order_by(Flat.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def get_flats(db: Session, skip: int = 0, limit: int = 100) -> list[Flat]:
    """Compatibility alias for list_flats."""
    return list_flats(db, skip, limit)


def update_flat(db: Session, flat_id: int, flat: FlatUpdate) -> Flat | None:
    """Partially update a flat; block_id cannot be changed through this schema."""
    db_flat = get_flat(db, flat_id)
    if db_flat is None:
        return None

    for field, value in flat.model_dump(exclude_unset=True).items():
        setattr(db_flat, field, value)
    return commit_and_refresh(db, db_flat)


def delete_flat(db: Session, flat_id: int) -> Flat | None:
    db_flat = get_flat(db, flat_id)
    if db_flat is None:
        return None

    return delete_and_commit(db, db_flat)
