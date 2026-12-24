from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import crud
from app.crud.community import EventTimeRangeError
from app.dependencies import get_db
from app.schemas import (
    AnnouncementCreate,
    AnnouncementRead,
    AnnouncementUpdate,
    CommunityEventCreate,
    CommunityEventRead,
    CommunityEventUpdate,
)

from .errors import raise_integrity_conflict

announcement_router = APIRouter(
    prefix="/api/announcements",
    tags=["Announcements"],
)
event_router = APIRouter(prefix="/api/events", tags=["Community Events"])


@announcement_router.post(
    "/",
    response_model=AnnouncementRead,
    status_code=status.HTTP_201_CREATED,
)
def create_announcement(
    announcement: AnnouncementCreate,
    db: Session = Depends(get_db),
) -> AnnouncementRead:
    try:
        created = crud.create_announcement(db, announcement)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Society not found.",
        )
    return created


@announcement_router.get("/", response_model=list[AnnouncementRead])
def list_announcements(
    society_id: Annotated[int | None, Query(gt=0)] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[AnnouncementRead]:
    return crud.list_announcements(
        db,
        skip=skip,
        limit=limit,
        society_id=society_id,
    )


@announcement_router.get("/{announcement_id}", response_model=AnnouncementRead)
def get_announcement(
    announcement_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> AnnouncementRead:
    announcement = crud.get_announcement(db, announcement_id)
    if announcement is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Announcement not found.",
        )
    return announcement


@announcement_router.patch(
    "/{announcement_id}",
    response_model=AnnouncementRead,
)
def update_announcement(
    announcement_id: Annotated[int, Path(gt=0)],
    announcement: AnnouncementUpdate,
    db: Session = Depends(get_db),
) -> AnnouncementRead:
    try:
        updated = crud.update_announcement(db, announcement_id, announcement)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Announcement not found.",
        )
    return updated


@event_router.post(
    "/",
    response_model=CommunityEventRead,
    status_code=status.HTTP_201_CREATED,
)
def create_community_event(
    event: CommunityEventCreate,
    db: Session = Depends(get_db),
) -> CommunityEventRead:
    try:
        created = crud.create_community_event(db, event)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Society not found.",
        )
    return created


@event_router.get("/upcoming", response_model=list[CommunityEventRead])
def list_upcoming_events(
    society_id: Annotated[int | None, Query(gt=0)] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[CommunityEventRead]:
    return crud.list_upcoming_community_events(
        db,
        datetime.now(timezone.utc),
        skip=skip,
        limit=limit,
        society_id=society_id,
    )


@event_router.get("/", response_model=list[CommunityEventRead])
def list_community_events(
    society_id: Annotated[int | None, Query(gt=0)] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[CommunityEventRead]:
    return crud.list_community_events(
        db,
        skip=skip,
        limit=limit,
        society_id=society_id,
    )


@event_router.get("/{event_id}", response_model=CommunityEventRead)
def get_community_event(
    event_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> CommunityEventRead:
    event = crud.get_community_event(db, event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )
    return event


@event_router.patch("/{event_id}", response_model=CommunityEventRead)
def update_community_event(
    event_id: Annotated[int, Path(gt=0)],
    event: CommunityEventUpdate,
    db: Session = Depends(get_db),
) -> CommunityEventRead:
    try:
        updated = crud.update_community_event(db, event_id, event)
    except EventTimeRangeError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="end_time cannot be earlier than start_time.",
        ) from error
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )
    return updated
