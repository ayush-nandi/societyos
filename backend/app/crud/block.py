from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Block, Society
from app.schemas import BlockCreate, BlockUpdate

from .base import commit_and_refresh, delete_and_commit, validate_pagination


def create_block(db: Session, block: BlockCreate) -> Block | None:
    """Create a block under an existing society, or return None if society is missing."""
    if db.get(Society, block.society_id) is None:
        return None
    db_block = Block(**block.model_dump())
    try:
        db.add(db_block)
        return commit_and_refresh(db, db_block)
    except Exception:
        db.rollback()
        raise


def get_block(db: Session, block_id: int) -> Block | None:
    return db.get(Block, block_id)


def list_blocks(db: Session, skip: int = 0, limit: int = 100) -> list[Block]:
    """Return blocks ordered by ID for pagination."""
    validate_pagination(skip, limit)
    statement = select(Block).order_by(Block.id).offset(skip).limit(limit)
    return list(db.scalars(statement).all())


def list_blocks_by_society(
    db: Session,
    society_id: int,
    skip: int = 0,
    limit: int = 100,
) -> list[Block]:
    """Return blocks for a society ordered by ID."""
    validate_pagination(skip, limit)
    statement = (
        select(Block)
        .where(Block.society_id == society_id)
        .order_by(Block.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def get_blocks(db: Session, skip: int = 0, limit: int = 100) -> list[Block]:
    """Compatibility alias for list_blocks."""
    return list_blocks(db, skip, limit)


def update_block(db: Session, block_id: int, block: BlockUpdate) -> Block | None:
    """Update a block name; society_id cannot be changed through this schema."""
    db_block = get_block(db, block_id)
    if db_block is None:
        return None

    for field, value in block.model_dump(exclude_unset=True).items():
        setattr(db_block, field, value)
    return commit_and_refresh(db, db_block)


def delete_block(db: Session, block_id: int) -> Block | None:
    db_block = get_block(db, block_id)
    if db_block is None:
        return None

    return delete_and_commit(db, db_block)
