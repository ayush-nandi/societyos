from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.models import MaintenanceTask, TaskStatus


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


def task_payload(
    society_id: int,
    *,
    title: str = "Clean sewage system",
    assigned_to_user_id: int | None = None,
    priority: str = "normal",
    due_date: str = "2026-12-31",
    status: str = "pending",
) -> dict[str, int | str | None]:
    return {
        "society_id": society_id,
        "assigned_to_user_id": assigned_to_user_id,
        "title": title,
        "description": "Schedule the annual maintenance work.",
        "priority": priority,
        "due_date": due_date,
        "status": status,
    }


def test_task_creation_assignment_and_persisted_values(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    society_id, user_id = create_member(
        client,
        society_name="Task Society",
        email="assignee@example.com",
    )
    created = client.post(
        "/api/tasks/",
        json=task_payload(
            society_id,
            assigned_to_user_id=user_id,
            priority="high",
        ),
    )
    assert created.status_code == 201
    task = created.json()
    assert task["status"] == "pending"
    assert task["priority"] == "high"
    assert task["assigned_to_user_id"] == user_id
    assert task["completed_date"] is None

    with api_session_factory() as db:
        stored = db.get(MaintenanceTask, task["id"])
        assert stored is not None
        assert stored.society_id == society_id
        assert stored.assigned_to_user_id == user_id
        assert stored.due_date == date(2026, 12, 31)
        assert stored.status is TaskStatus.PENDING


def test_task_assignment_validation_filters_and_completion(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    society_id, user_id = create_member(
        client,
        society_name="Task Society One",
        email="task-member@example.com",
    )
    other_society_id, other_user_id = create_member(
        client,
        society_name="Task Society Two",
        email="other-task-member@example.com",
    )
    assert client.post(
        "/api/tasks/",
        json=task_payload(9999),
    ).status_code == 404
    assert client.post(
        "/api/tasks/",
        json=task_payload(society_id, assigned_to_user_id=9999),
    ).status_code == 404
    assert client.post(
        "/api/tasks/",
        json=task_payload(society_id, assigned_to_user_id=other_user_id),
    ).status_code == 404

    first = client.post(
        "/api/tasks/",
        json=task_payload(
            society_id,
            assigned_to_user_id=user_id,
            priority="high",
        ),
    )
    second = client.post(
        "/api/tasks/",
        json=task_payload(
            society_id,
            title="Repair park lights",
            priority="high",
        ),
    )
    other = client.post(
        "/api/tasks/",
        json=task_payload(other_society_id, assigned_to_user_id=other_user_id),
    )
    assert [first.status_code, second.status_code, other.status_code] == [201, 201, 201]

    filtered = client.get(
        "/api/tasks/",
        params={
            "society_id": society_id,
            "status": "pending",
            "priority": "high",
            "assigned_to_user_id": user_id,
        },
    )
    assert [item["id"] for item in filtered.json()] == [first.json()["id"]]
    assert [
        item["id"]
        for item in client.get(
            "/api/tasks/",
            params={"society_id": other_society_id},
        ).json()
    ] == [other.json()["id"]]

    completed = client.patch(
        f"/api/tasks/{first.json()['id']}",
        json={"status": "completed"},
    )
    assert completed.status_code == 200
    assert completed.json()["completed_date"] == date.today().isoformat()
    with api_session_factory() as db:
        stored = db.get(MaintenanceTask, first.json()["id"])
        assert stored is not None
        assert stored.status is TaskStatus.COMPLETED
        assert stored.completed_date == date.today()

    reopened = client.patch(
        f"/api/tasks/{first.json()['id']}",
        json={"status": "in_progress"},
    )
    assert reopened.status_code == 200
    assert reopened.json()["completed_date"] is None
    assert client.patch(
        f"/api/tasks/{first.json()['id']}",
        json={"assigned_to_user_id": other_user_id},
    ).status_code == 404


def test_task_invalid_dates_and_values_return_422(client: TestClient) -> None:
    society_id, _user_id = create_member(
        client,
        society_name="Task Validation Society",
        email="validation-member@example.com",
    )
    payload = task_payload(society_id)
    assert client.post(
        "/api/tasks/",
        json={**payload, "due_date": "not-a-date"},
    ).status_code == 422
    assert client.post(
        "/api/tasks/",
        json={**payload, "priority": "urgent"},
    ).status_code == 422
    assert client.post(
        "/api/tasks/",
        json={**payload, "status": "cancelled"},
    ).status_code == 422
    assert client.patch(
        "/api/tasks/1",
        json={"description": None},
    ).status_code == 422

def test_task_due_date_validation(client: TestClient) -> None:
    society_id, _ = create_member(
        client,
        society_name="Due Date Society",
        email="due-date@example.com",
    )

    today = date.today()
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)

    payload = task_payload(
        society_id,
        due_date=tomorrow.isoformat(),
    )

    # Reject past and present dates on creation
    for invalid_date in (yesterday, today):
        response = client.post(
            "/api/tasks/",
            json={**payload, "due_date": invalid_date.isoformat()},
        )
        assert response.status_code == 422

    # Accept future date
    created = client.post("/api/tasks/", json=payload)
    assert created.status_code == 201

    task_id = created.json()["id"]

    # Reject past and present dates on update
    for invalid_date in (yesterday, today):
        response = client.patch(
            f"/api/tasks/{task_id}",
            json={"due_date": invalid_date.isoformat()},
        )
        assert response.status_code == 422

    # Allow status-only updates
    response = client.patch(
        f"/api/tasks/{task_id}",
        json={"status": "completed"},
    )
    assert response.status_code == 200