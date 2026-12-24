from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Announcement, CommunityEvent, Society
from app.schemas import (
    AnnouncementCreate,
    AnnouncementUpdate,
    CommunityEventCreate,
    CommunityEventUpdate,
)

from .base import commit_and_refresh, validate_pagination


class EventTimeRangeError(Exception):
    pass


def create_announcement(
    db: Session,
    announcement: AnnouncementCreate,
) -> Announcement | None:
    if db.get(Society, announcement.society_id) is None:
        return None
    db_announcement = Announcement(**announcement.model_dump())
    db.add(db_announcement)
    return commit_and_refresh(db, db_announcement)


def get_announcement(db: Session, announcement_id: int) -> Announcement | None:
    return db.get(Announcement, announcement_id)


def list_announcements(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    *,
    society_id: int | None = None,
) -> list[Announcement]:
    validate_pagination(skip, limit)
    statement = select(Announcement)
    if society_id is not None:
        statement = statement.where(Announcement.society_id == society_id)
    statement = statement.order_by(
        Announcement.publication_date.desc(),
        Announcement.id,
    ).offset(skip).limit(limit)
    return list(db.scalars(statement).all())


def update_announcement(
    db: Session,
    announcement_id: int,
    announcement: AnnouncementUpdate,
) -> Announcement | None:
    db_announcement = get_announcement(db, announcement_id)
    if db_announcement is None:
        return None
    for field, value in announcement.model_dump(exclude_unset=True).items():
        setattr(db_announcement, field, value)
    return commit_and_refresh(db, db_announcement)


def create_community_event(
    db: Session,
    event: CommunityEventCreate,
) -> CommunityEvent | None:
    if db.get(Society, event.society_id) is None:
        return None
    db_event = CommunityEvent(**event.model_dump())
    db.add(db_event)
    return commit_and_refresh(db, db_event)


def get_community_event(
    db: Session,
    event_id: int,
) -> CommunityEvent | None:
    return db.get(CommunityEvent, event_id)


def list_community_events(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    *,
    society_id: int | None = None,
) -> list[CommunityEvent]:
    validate_pagination(skip, limit)
    statement = select(CommunityEvent)
    if society_id is not None:
        statement = statement.where(CommunityEvent.society_id == society_id)
    statement = (
        statement.order_by(CommunityEvent.start_time, CommunityEvent.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def list_upcoming_community_events(
    db: Session,
    now: datetime,
    skip: int = 0,
    limit: int = 100,
    *,
    society_id: int | None = None,
) -> list[CommunityEvent]:
    validate_pagination(skip, limit)
    statement = select(CommunityEvent).where(CommunityEvent.start_time >= now)
    if society_id is not None:
        statement = statement.where(CommunityEvent.society_id == society_id)
    statement = (
        statement.order_by(CommunityEvent.start_time, CommunityEvent.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def update_community_event(
    db: Session,
    event_id: int,
    event: CommunityEventUpdate,
) -> CommunityEvent | None:
    db_event = get_community_event(db, event_id)
    if db_event is None:
        return None
    event_data = event.model_dump(exclude_unset=True)
    start_time = event_data.get("start_time", db_event.start_time)
    end_time = event_data.get("end_time", db_event.end_time)
    if end_time is not None and end_time < start_time:
        raise EventTimeRangeError
    for field, value in event_data.items():
        setattr(db_event, field, value)
    return commit_and_refresh(db, db_event)
