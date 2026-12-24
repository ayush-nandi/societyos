from typing import TypeVar

from sqlalchemy.orm import Session

ModelT = TypeVar("ModelT")


def commit_and_refresh(db: Session, instance: ModelT) -> ModelT:
    try:
        db.commit()
        db.refresh(instance)
        return instance
    except Exception:
        db.rollback()
        raise


def delete_and_commit(db: Session, instance: ModelT) -> ModelT:
    try:
        db.delete(instance)
        db.commit()
        return instance
    except Exception:
        db.rollback()
        raise


def validate_pagination(skip: int, limit: int) -> None:
    if skip < 0:
        raise ValueError("skip must be non-negative")
    if limit < 0:
        raise ValueError("limit must be non-negative")
