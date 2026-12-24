from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models import (
    Block,
    Complaint,
    ComplaintCategory,
    ComplaintPriority,
    ComplaintStatus,
    Flat,
    FlatMembership,
    MembershipType,
    Society,
    User,
    UserRole,
)


def create_member(
    client: TestClient,
    *,
    society_name: str,
    email: str,
) -> tuple[int, int]:
    society = client.post(
        "/api/societies/",
        json={
            "name": society_name,
            "address": "10 Garden Road",
            "city": "Pune",
            "pincode": "411001",
        },
    )
    assert society.status_code == 201
    block = client.post(
        "/api/blocks/",
        json={"name": "A", "society_id": society.json()["id"]},
    )
    assert block.status_code == 201
    flat = client.post(
        "/api/flats/",
        json={"flat_number": "101", "block_id": block.json()["id"]},
    )
    assert flat.status_code == 201
    user = client.post(
        "/api/users/",
        json={
            "full_name": "A Resident",
            "email": email,
            "password": "resident-password",
        },
    )
    assert user.status_code == 201
    membership = client.post(
        "/api/flat-memberships/",
        json={
            "flat_id": flat.json()["id"],
            "user_id": user.json()["id"],
            "membership_type": "resident",
        },
    )
    assert membership.status_code == 201
    return society.json()["id"], user.json()["id"]


def complaint_payload(
    society_id: int,
    user_id: int,
    *,
    title: str = "Leaking pipe",
    category: str = "plumbing",
    priority: str = "high",
) -> dict[str, int | str]:
    return {
        "society_id": society_id,
        "submitted_by_user_id": user_id,
        "title": title,
        "description": "Water is leaking in the common hallway.",
        "category": category,
        "priority": priority,
    }


def test_complaint_creation_checks_membership_and_persists_values(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    society_id, user_id = create_member(
        client,
        society_name="Complaint Society",
        email="complainer@example.com",
    )
    created = client.post(
        "/api/complaints/",
        json=complaint_payload(society_id, user_id),
    )
    assert created.status_code == 201
    item = created.json()
    assert item["status"] == "open"
    assert item["category"] == "plumbing"
    assert item["priority"] == "high"

    with api_session_factory() as db:
        stored = db.get(Complaint, item["id"])
        assert stored is not None
        assert stored.society_id == society_id
        assert stored.submitted_by_user_id == user_id
        assert stored.status is ComplaintStatus.OPEN
        assert stored.category is ComplaintCategory.PLUMBING
        assert stored.priority is ComplaintPriority.HIGH

    assert client.get(f"/api/complaints/{item['id']}").json() == item


def test_complaint_missing_references_and_membership_mismatch(
    client: TestClient,
) -> None:
    society_id, user_id = create_member(
        client,
        society_name="Complaint Society",
        email="member@example.com",
    )
    other_society_id, _other_user_id = create_member(
        client,
        society_name="Other Society",
        email="other@example.com",
    )
    assert client.post(
        "/api/complaints/",
        json=complaint_payload(9999, user_id),
    ).status_code == 404
    assert client.post(
        "/api/complaints/",
        json=complaint_payload(society_id, 9999),
    ).status_code == 404
    assert client.post(
        "/api/complaints/",
        json=complaint_payload(other_society_id, user_id),
    ).status_code == 404


def test_complaint_filters_status_updates_and_society_isolation(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    society_id, user_id = create_member(
        client,
        society_name="First Complaint Society",
        email="first-complainer@example.com",
    )
    other_society_id, other_user_id = create_member(
        client,
        society_name="Second Complaint Society",
        email="second-complainer@example.com",
    )
    first = client.post(
        "/api/complaints/",
        json=complaint_payload(society_id, user_id),
    )
    second = client.post(
        "/api/complaints/",
        json=complaint_payload(
            society_id,
            user_id,
            title="Broken light",
            category="electrical",
            priority="low",
        ),
    )
    other = client.post(
        "/api/complaints/",
        json=complaint_payload(other_society_id, other_user_id),
    )
    assert [first.status_code, second.status_code, other.status_code] == [201, 201, 201]

    filtered = client.get(
        "/api/complaints/",
        params={
            "society_id": society_id,
            "submitted_by_user_id": user_id,
            "status": "open",
            "priority": "low",
            "limit": 1,
        },
    )
    assert [item["id"] for item in filtered.json()] == [second.json()["id"]]
    assert [
        item["id"]
        for item in client.get(
            "/api/complaints/",
            params={"society_id": other_society_id},
        ).json()
    ] == [other.json()["id"]]

    resolved = client.patch(
        f"/api/complaints/{first.json()['id']}",
        json={"status": "resolved"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"
    with api_session_factory() as db:
        stored = db.get(Complaint, first.json()["id"])
        assert stored is not None
        assert stored.status is ComplaintStatus.RESOLVED

    assert client.patch(
        f"/api/complaints/{first.json()['id']}",
        json={"status": "invalid"},
    ).status_code == 422
    assert client.post(
        "/api/complaints/",
        json={**complaint_payload(society_id, user_id), "category": "unlisted"},
    ).status_code == 422
    assert client.post(
        "/api/complaints/",
        json={**complaint_payload(society_id, user_id), "priority": "urgent"},
    ).status_code == 422
    assert client.get("/api/complaints/9999").status_code == 404
    assert client.patch("/api/complaints/9999", json={"status": "open"}).status_code == 404
