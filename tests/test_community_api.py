from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.models import Announcement, CommunityEvent


def create_society(client: TestClient, name: str) -> int:
    society = client.post(
        "/api/societies/",
        json={
            "name": name,
            "address": "10 Garden Road",
            "city": "Pune",
            "pincode": "411001",
        },
    )
    assert society.status_code == 201
    return society.json()["id"]


def announcement_payload(
    society_id: int,
    *,
    title: str = "Water supply notice",
    publication_date: str = "2026-12-24T10:00:00+05:30",
) -> dict[str, int | str]:
    return {
        "society_id": society_id,
        "title": title,
        "content": "Water supply will be interrupted on Friday.",
        "publication_date": publication_date,
    }


def event_payload(
    society_id: int,
    start_time: datetime,
    *,
    title: str = "Community meeting",
    end_time: datetime | None = None,
) -> dict[str, int | str | None]:
    return {
        "society_id": society_id,
        "title": title,
        "description": "Monthly community meeting.",
        "location": "Clubhouse",
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat() if end_time else None,
    }


def test_announcement_create_filter_update_and_utc_persistence(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    society_id = create_society(client, "Announcements One")
    other_society_id = create_society(client, "Announcements Two")
    created = client.post(
        "/api/announcements/",
        json=announcement_payload(society_id),
    )
    other = client.post(
        "/api/announcements/",
        json=announcement_payload(
            other_society_id,
            title="Other society notice",
        ),
    )
    assert [created.status_code, other.status_code] == [201, 201]
    publication_time = datetime.fromisoformat(
        created.json()["publication_date"].replace("Z", "+00:00")
    )
    assert publication_time == datetime(2026, 12, 24, 4, 30, tzinfo=timezone.utc)
    assert [
        item["id"]
        for item in client.get(
            "/api/announcements/",
            params={"society_id": society_id},
        ).json()
    ] == [created.json()["id"]]

    updated = client.patch(
        f"/api/announcements/{created.json()['id']}",
        json={
            "content": "Updated notice.",
            "publication_date": "2026-12-25T00:00:00Z",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["content"] == "Updated notice."
    assert updated.json()["publication_date"] == "2026-12-25T00:00:00Z"
    with api_session_factory() as db:
        stored = db.get(Announcement, created.json()["id"])
        assert stored is not None
        assert stored.content == "Updated notice."
        assert stored.publication_date == datetime(
            2026,
            12,
            25,
            tzinfo=timezone.utc,
        )

    assert client.post(
        "/api/announcements/",
        json=announcement_payload(9999),
    ).status_code == 404
    assert client.post(
        "/api/announcements/",
        json={
            **announcement_payload(society_id),
            "publication_date": "2026-12-24T10:00:00",
        },
    ).status_code == 422
    assert client.get("/api/announcements/9999").status_code == 404


def test_event_validation_updates_and_upcoming_order(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    society_id = create_society(client, "Events One")
    other_society_id = create_society(client, "Events Two")
    now = datetime.now(timezone.utc)
    earlier = now + timedelta(hours=1)
    later = now + timedelta(hours=2)
    past = now - timedelta(hours=1)
    first = client.post(
        "/api/events/",
        json=event_payload(society_id, later, title="Later event"),
    )
    second = client.post(
        "/api/events/",
        json=event_payload(
            society_id,
            earlier,
            title="Earlier event",
            end_time=earlier + timedelta(minutes=30),
        ),
    )
    past_event = client.post(
        "/api/events/",
        json=event_payload(society_id, past, title="Past event"),
    )
    other_event = client.post(
        "/api/events/",
        json=event_payload(other_society_id, earlier, title="Other society event"),
    )
    assert [
        first.status_code,
        second.status_code,
        past_event.status_code,
        other_event.status_code,
    ] == [201, 201, 201, 201]

    upcoming = client.get(
        "/api/events/upcoming",
        params={"society_id": society_id},
    )
    assert [item["id"] for item in upcoming.json()] == [
        second.json()["id"],
        first.json()["id"],
    ]
    assert [
        item["id"]
        for item in client.get(
            "/api/events/",
            params={"society_id": other_society_id},
        ).json()
    ] == [other_event.json()["id"]]
    assert client.post(
        "/api/events/",
        json=event_payload(society_id, earlier, end_time=earlier - timedelta(minutes=1)),
    ).status_code == 422
    assert client.post(
        "/api/events/",
        json={
            **event_payload(society_id, earlier),
            "start_time": "2026-12-24T10:00:00",
        },
    ).status_code == 422

    updated = client.patch(
        f"/api/events/{second.json()['id']}",
        json={"title": "Updated meeting"},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated meeting"
    invalid_update = client.patch(
        f"/api/events/{second.json()['id']}",
        json={"end_time": (earlier - timedelta(minutes=1)).isoformat()},
    )
    assert invalid_update.status_code == 422
    unchanged = client.get(f"/api/events/{second.json()['id']}")
    assert unchanged.status_code == 200
    unchanged_end_time = datetime.fromisoformat(
        unchanged.json()["end_time"].replace("Z", "+00:00")
    )
    assert unchanged_end_time == earlier + timedelta(minutes=30)
    with api_session_factory() as db:
        stored = db.get(CommunityEvent, second.json()["id"])
        assert stored is not None
        assert stored.title == "Updated meeting"
        assert stored.start_time == earlier
        assert stored.end_time == earlier + timedelta(minutes=30)
