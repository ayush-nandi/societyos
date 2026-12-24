"""Event and announcement timestamps require ISO-8601 offsets and normalize to UTC."""

from datetime import datetime, timezone
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)


def _normalize_utc(value: datetime) -> datetime:
    if value.utcoffset() is None:
        raise ValueError("Timestamp must include a timezone offset.")
    return value.astimezone(timezone.utc)


UTCTimestamp = Annotated[datetime, AfterValidator(_normalize_utc)]
CommunityTitle = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=150),
]
AnnouncementContent = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]
EventDescription = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]
EventLocation = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=255),
]


class AnnouncementCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    society_id: int = Field(gt=0)
    title: CommunityTitle
    content: AnnouncementContent
    publication_date: UTCTimestamp


class AnnouncementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int = Field(gt=0)
    society_id: int = Field(gt=0)
    title: CommunityTitle
    content: AnnouncementContent
    publication_date: UTCTimestamp


class AnnouncementUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: CommunityTitle | None = None
    content: AnnouncementContent | None = None
    publication_date: UTCTimestamp | None = None

    @model_validator(mode="after")
    def reject_null_values(self) -> "AnnouncementUpdate":
        null_fields = [
            field
            for field in ("title", "content", "publication_date")
            if field in self.model_fields_set and getattr(self, field) is None
        ]
        if null_fields:
            raise ValueError(f"Fields cannot be null: {', '.join(null_fields)}")
        return self


class CommunityEventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    society_id: int = Field(gt=0)
    title: CommunityTitle
    description: EventDescription
    location: EventLocation
    start_time: UTCTimestamp
    end_time: UTCTimestamp | None = None

    @model_validator(mode="after")
    def validate_time_range(self) -> "CommunityEventCreate":
        if self.end_time is not None and self.end_time < self.start_time:
            raise ValueError("end_time cannot be earlier than start_time")
        return self


class CommunityEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int = Field(gt=0)
    society_id: int = Field(gt=0)
    title: CommunityTitle
    description: EventDescription
    location: EventLocation
    start_time: UTCTimestamp
    end_time: UTCTimestamp | None


class CommunityEventUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: CommunityTitle | None = None
    description: EventDescription | None = None
    location: EventLocation | None = None
    start_time: UTCTimestamp | None = None
    end_time: UTCTimestamp | None = None

    @model_validator(mode="after")
    def validate_supplied_time_range(self) -> "CommunityEventUpdate":
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.end_time < self.start_time
        ):
            raise ValueError("end_time cannot be earlier than start_time")
        null_fields = [
            field
            for field in ("title", "description", "location", "start_time")
            if field in self.model_fields_set and getattr(self, field) is None
        ]
        if null_fields:
            raise ValueError(f"Fields cannot be null: {', '.join(null_fields)}")
        return self
