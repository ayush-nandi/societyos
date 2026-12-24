from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Block,
    Complaint,
    ComplaintPriority,
    ComplaintStatus,
    Flat,
    FlatMembership,
    Society,
    User,
)
from app.schemas import ComplaintCreate, ComplaintUpdate

from .base import commit_and_refresh, validate_pagination


def create_complaint(db: Session, complaint: ComplaintCreate) -> Complaint | None:
    if db.get(Society, complaint.society_id) is None:
        return None
    if db.get(User, complaint.submitted_by_user_id) is None:
        return None
    membership = db.scalar(
        select(FlatMembership.id)
        .join(Flat, FlatMembership.flat_id == Flat.id)
        .join(Block, Flat.block_id == Block.id)
        .where(
            FlatMembership.user_id == complaint.submitted_by_user_id,
            Block.society_id == complaint.society_id,
        )
        .limit(1)
    )
    if membership is None:
        return None
    db_complaint = Complaint(**complaint.model_dump())
    db.add(db_complaint)
    return commit_and_refresh(db, db_complaint)


def get_complaint(db: Session, complaint_id: int) -> Complaint | None:
    return db.get(Complaint, complaint_id)


def list_complaints(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    *,
    society_id: int | None = None,
    submitted_by_user_id: int | None = None,
    status: ComplaintStatus | None = None,
    priority: ComplaintPriority | None = None,
) -> list[Complaint]:
    validate_pagination(skip, limit)
    statement = select(Complaint)
    if society_id is not None:
        statement = statement.where(Complaint.society_id == society_id)
    if submitted_by_user_id is not None:
        statement = statement.where(
            Complaint.submitted_by_user_id == submitted_by_user_id
        )
    if status is not None:
        statement = statement.where(Complaint.status == status)
    if priority is not None:
        statement = statement.where(Complaint.priority == priority)
    statement = statement.order_by(Complaint.id).offset(skip).limit(limit)
    return list(db.scalars(statement).all())


def update_complaint(
    db: Session,
    complaint_id: int,
    complaint: ComplaintUpdate,
) -> Complaint | None:
    db_complaint = get_complaint(db, complaint_id)
    if db_complaint is None:
        return None
    for field, value in complaint.model_dump(exclude_unset=True).items():
        setattr(db_complaint, field, value)
    return commit_and_refresh(db, db_complaint)
