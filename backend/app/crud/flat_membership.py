from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Flat, FlatMembership, User
from app.schemas import FlatMembershipCreate, FlatMembershipUpdate

from .base import commit_and_refresh, delete_and_commit, validate_pagination


def create_flat_membership(
    db: Session,
    membership: FlatMembershipCreate,
) -> FlatMembership | None:
    """Create a membership after verifying its flat and user exist."""
    if db.get(Flat, membership.flat_id) is None or db.get(User, membership.user_id) is None:
        return None
    db_membership = FlatMembership(**membership.model_dump())
    db.add(db_membership)
    return commit_and_refresh(db, db_membership)


def get_flat_membership(
    db: Session,
    membership_id: int,
) -> FlatMembership | None:
    return db.get(FlatMembership, membership_id)


def update_flat_membership(
    db: Session,
    membership_id: int,
    membership: FlatMembershipUpdate,
) -> FlatMembership | None:
    """Update a membership type, or return None if the membership is missing."""
    db_membership = get_flat_membership(db, membership_id)
    if db_membership is None:
        return None

    for field, value in membership.model_dump(exclude_unset=True).items():
        setattr(db_membership, field, value)
    return commit_and_refresh(db, db_membership)


def list_memberships_by_flat(
    db: Session,
    flat_id: int,
    skip: int = 0,
    limit: int = 100,
) -> list[FlatMembership]:
    """Return memberships for a flat ordered by ID."""
    validate_pagination(skip, limit)
    statement = (
        select(FlatMembership)
        .where(FlatMembership.flat_id == flat_id)
        .order_by(FlatMembership.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def list_memberships_by_user(
    db: Session,
    user_id: int,
    skip: int = 0,
    limit: int = 100,
) -> list[FlatMembership]:
    """Return memberships for a user ordered by ID."""
    validate_pagination(skip, limit)
    statement = (
        select(FlatMembership)
        .where(FlatMembership.user_id == user_id)
        .order_by(FlatMembership.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def get_flat_memberships(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> list[FlatMembership]:
    """Return all memberships ordered by ID for pagination."""
    validate_pagination(skip, limit)
    statement = select(FlatMembership).order_by(FlatMembership.id).offset(skip).limit(limit)
    return list(db.scalars(statement).all())


def delete_flat_membership(
    db: Session,
    membership_id: int,
) -> FlatMembership | None:
    db_membership = get_flat_membership(db, membership_id)
    if db_membership is None:
        return None

    return delete_and_commit(db, db_membership)
