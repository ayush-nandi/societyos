from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import crud
from app.dependencies import get_db
from app.models import ComplaintPriority, ComplaintStatus
from app.schemas import ComplaintCreate, ComplaintRead, ComplaintUpdate

from .errors import raise_integrity_conflict

router = APIRouter(prefix="/api/complaints", tags=["Complaints"])


@router.post("/", response_model=ComplaintRead, status_code=status.HTTP_201_CREATED)
def create_complaint(
    complaint: ComplaintCreate,
    db: Session = Depends(get_db),
) -> ComplaintRead:
    try:
        created = crud.create_complaint(db, complaint)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Society, user, or society membership not found.",
        )
    return created


@router.get("/", response_model=list[ComplaintRead])
def list_complaints(
    society_id: Annotated[int | None, Query(gt=0)] = None,
    submitted_by_user_id: Annotated[int | None, Query(gt=0)] = None,
    complaint_status: ComplaintStatus | None = Query(default=None, alias="status"),
    priority: ComplaintPriority | None = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[ComplaintRead]:
    return crud.list_complaints(
        db,
        skip=skip,
        limit=limit,
        society_id=society_id,
        submitted_by_user_id=submitted_by_user_id,
        status=complaint_status,
        priority=priority,
    )


@router.get("/{complaint_id}", response_model=ComplaintRead)
def get_complaint(
    complaint_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> ComplaintRead:
    complaint = crud.get_complaint(db, complaint_id)
    if complaint is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found.",
        )
    return complaint


@router.patch("/{complaint_id}", response_model=ComplaintRead)
def update_complaint(
    complaint_id: Annotated[int, Path(gt=0)],
    complaint: ComplaintUpdate,
    db: Session = Depends(get_db),
) -> ComplaintRead:
    try:
        updated = crud.update_complaint(db, complaint_id, complaint)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found.",
        )
    return updated
