from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import Block, Flat, FlatStatus, MaintenanceBill, PaymentStatus
from app.schemas import SocietyDashboardRead


def create_society(client: TestClient, name: str) -> int:
    response = client.post(
        "/api/societies/",
        json={
            "name": name,
            "address": "10 Garden Road",
            "city": "Pune",
            "pincode": "411001",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_block(client: TestClient, society_id: int, name: str) -> int:
    response = client.post(
        "/api/blocks/",
        json={"name": name, "society_id": society_id},
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_flat(
    client: TestClient,
    block_id: int,
    flat_number: str,
    flat_status: FlatStatus = FlatStatus.EMPTY,
) -> int:
    response = client.post(
        "/api/flats/",
        json={
            "flat_number": flat_number,
            "block_id": block_id,
            "status": flat_status.value,
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_user(client: TestClient, email: str) -> int:
    response = client.post(
        "/api/users/",
        json={
            "full_name": "Dashboard Resident",
            "email": email,
            "password": "resident-password",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def add_membership(
    client: TestClient,
    flat_id: int,
    user_id: int,
    membership_type: str,
) -> None:
    response = client.post(
        "/api/flat-memberships/",
        json={
            "flat_id": flat_id,
            "user_id": user_id,
            "membership_type": membership_type,
        },
    )
    assert response.status_code == 201


def create_bill(
    client: TestClient,
    flat_id: int,
    billing_month: str,
    amount: str,
) -> dict:
    response = client.post(
        "/api/bills/",
        json={
            "flat_id": flat_id,
            "billing_month": billing_month,
            "amount": amount,
        },
    )
    assert response.status_code == 201
    return response.json()


def create_complaint(
    client: TestClient,
    society_id: int,
    user_id: int,
    title: str,
    *,
    category: str = "plumbing",
    priority: str = "normal",
) -> dict:
    response = client.post(
        "/api/complaints/",
        json={
            "society_id": society_id,
            "submitted_by_user_id": user_id,
            "title": title,
            "description": f"{title} description.",
            "category": category,
            "priority": priority,
        },
    )
    assert response.status_code == 201
    return response.json()


def create_task(
    client: TestClient,
    society_id: int,
    title: str,
    due_date: str = "2026-12-31",
) -> dict:
    response = client.post(
        "/api/tasks/",
        json={
            "society_id": society_id,
            "title": title,
            "description": f"{title} description.",
            "due_date": due_date,
        },
    )
    assert response.status_code == 201
    return response.json()


def create_event(
    client: TestClient,
    society_id: int,
    title: str,
    start_time: datetime,
    location: str = "Clubhouse",
) -> dict:
    response = client.post(
        "/api/events/",
        json={
            "society_id": society_id,
            "title": title,
            "description": f"{title} description.",
            "location": location,
            "start_time": start_time.isoformat(),
        },
    )
    assert response.status_code == 201
    return response.json()


def test_dashboard_aggregates_real_records_without_join_duplication(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    society_id = create_society(client, "Dashboard Society")
    block_a = create_block(client, society_id, "A")
    block_b = create_block(client, society_id, "B")
    empty_flat = create_flat(client, block_a, "101", FlatStatus.EMPTY)
    occupied_flat = create_flat(client, block_a, "102", FlatStatus.OCCUPIED)
    rented_flat = create_flat(client, block_b, "201", FlatStatus.RENTED)

    owner_id = create_user(client, "dashboard-owner@example.com")
    resident_id = create_user(client, "dashboard-resident@example.com")
    # owner_id owns 2 flats (counted once as owner)
    add_membership(client, empty_flat, owner_id, "owner")
    add_membership(client, occupied_flat, owner_id, "owner")
    # resident_id resides in 2 flats (counted once as resident)
    add_membership(client, occupied_flat, resident_id, "resident")
    add_membership(client, rented_flat, resident_id, "resident")

    # Bills span multiple months; paid bill excluded from outstanding dues
    create_bill(client, empty_flat, "2025-01-01", "100.00")
    paid_bill = create_bill(client, occupied_flat, "2026-01-01", "50.00")
    create_bill(client, rented_flat, "2026-02-01", "25.00")
    assert client.post(f"/api/bills/{paid_bill['id']}/pay").status_code == 200

    # Complaints across all three statuses
    create_complaint(client, society_id, resident_id, "Open issue")
    in_progress_complaint = create_complaint(
        client,
        society_id,
        resident_id,
        "In progress issue",
        category="security",
    )
    resolved_complaint = create_complaint(
        client,
        society_id,
        resident_id,
        "Resolved issue",
        category="electrical",
        priority="low",
    )
    assert client.patch(
        f"/api/complaints/{in_progress_complaint['id']}",
        json={"status": "in_progress"},
    ).status_code == 200
    assert client.patch(
        f"/api/complaints/{resolved_complaint['id']}",
        json={"status": "resolved"},
    ).status_code == 200

    # Tasks across all three statuses (in_progress excluded from pending/completed)
    create_task(client, society_id, "Pending maintenance", "2026-12-31")
    in_progress_task = create_task(client, society_id, "Active maintenance", "2026-12-15")
    completed_task = create_task(client, society_id, "Completed maintenance", "2026-12-01")
    assert client.patch(
        f"/api/tasks/{in_progress_task['id']}",
        json={"status": "in_progress"},
    ).status_code == 200
    assert client.patch(
        f"/api/tasks/{completed_task['id']}",
        json={"status": "completed"},
    ).status_code == 200

    # Events: one past, two upcoming created out of chronological order
    now = datetime.now(timezone.utc)
    create_event(client, society_id, "Past event", now - timedelta(days=1))
    later_event = create_event(client, society_id, "Later event", now + timedelta(days=2))
    earlier_event = create_event(
        client,
        society_id,
        "Earlier event",
        now + timedelta(days=1),
        location="Garden",
    )

    # Second society with records in every category must not leak into society_id
    other_society_id = create_society(client, "Different Society")
    other_block = create_block(client, other_society_id, "X")
    other_flat = create_flat(client, other_block, "901", FlatStatus.OCCUPIED)
    other_user = create_user(client, "other-society@example.com")
    add_membership(client, other_flat, other_user, "owner")
    add_membership(client, other_flat, other_user, "resident")
    other_paid = create_bill(client, other_flat, "2026-01-01", "500.00")
    assert client.post(f"/api/bills/{other_paid['id']}/pay").status_code == 200
    create_bill(client, other_flat, "2026-02-01", "999.00")
    create_complaint(client, other_society_id, other_user, "Other complaint")
    create_task(client, other_society_id, "Other pending task")
    other_done = create_task(client, other_society_id, "Other completed task")
    assert client.patch(
        f"/api/tasks/{other_done['id']}",
        json={"status": "completed"},
    ).status_code == 200
    create_event(client, other_society_id, "Other upcoming event", now + timedelta(hours=1))

    response = client.get(f"/api/societies/{society_id}/dashboard")
    assert response.status_code == 200
    dashboard = response.json()
    validated = SocietyDashboardRead.model_validate(dashboard)

    assert validated.society_id == society_id
    assert validated.total_blocks == 2
    assert validated.total_flats == 3
    assert dashboard["flat_counts_by_status"] == {
        "occupied": 1,
        "rented": 1,
        "empty": 1,
    }
    assert validated.distinct_owner_count == 1
    assert validated.distinct_resident_count == 1
    assert validated.paid_bill_count == 1
    assert validated.unpaid_bill_count == 2
    assert validated.outstanding_dues == Decimal("125.00")
    assert validated.billing_period_scope == "all_months"
    assert dashboard["complaint_counts_by_status"] == {
        "open": 1,
        "in_progress": 1,
        "resolved": 1,
    }
    assert validated.pending_task_count == 1
    assert validated.completed_task_count == 1
    assert [event["id"] for event in dashboard["upcoming_events"]] == [
        earlier_event["id"],
        later_event["id"],
    ]

    with api_session_factory() as db:
        assert db.scalar(
            select(func.count(Block.id)).where(Block.society_id == society_id)
        ) == 2
        assert db.scalar(
            select(func.count(Flat.id))
            .join(Block, Flat.block_id == Block.id)
            .where(Block.society_id == society_id)
        ) == 3
        assert db.scalar(
            select(func.count(MaintenanceBill.id))
            .join(Flat, MaintenanceBill.flat_id == Flat.id)
            .join(Block, Flat.block_id == Block.id)
            .where(
                Block.society_id == society_id,
                MaintenanceBill.payment_status == PaymentStatus.UNPAID,
            )
        ) == 2


def test_dashboard_counts_dual_role_user_in_both_categories_and_deduplicates_multi_flat(
    client: TestClient,
) -> None:
    society_id = create_society(client, "Dual Role Society")
    block_id = create_block(client, society_id, "A")
    flat_1 = create_flat(client, block_id, "101", FlatStatus.OCCUPIED)
    flat_2 = create_flat(client, block_id, "102", FlatStatus.RENTED)
    flat_3 = create_flat(client, block_id, "103", FlatStatus.OCCUPIED)

    dual_user = create_user(client, "dual-role@example.com")
    owner_only = create_user(client, "owner-only@example.com")

    # dual_user is both owner and resident across multiple flats
    add_membership(client, flat_1, dual_user, "owner")
    add_membership(client, flat_1, dual_user, "resident")
    add_membership(client, flat_2, dual_user, "owner")
    add_membership(client, flat_3, dual_user, "resident")
    # owner_only owns two flats (must count once as owner, zero as resident)
    add_membership(client, flat_2, owner_only, "owner")
    add_membership(client, flat_3, owner_only, "owner")

    # Add a membership for dual_user in another society to confirm scoping
    other_society_id = create_society(client, "Other Dual Society")
    other_block = create_block(client, other_society_id, "Z")
    other_flat = create_flat(client, other_block, "999")
    add_membership(client, other_flat, dual_user, "owner")
    add_membership(client, other_flat, owner_only, "resident")

    response = client.get(f"/api/societies/{society_id}/dashboard")
    assert response.status_code == 200
    dashboard = response.json()
    assert dashboard["total_blocks"] == 1
    assert dashboard["total_flats"] == 3
    assert dashboard["distinct_owner_count"] == 2
    assert dashboard["distinct_resident_count"] == 1


def test_dashboard_outstanding_dues_are_decimal_safe(client: TestClient) -> None:
    society_id = create_society(client, "Decimal Billing Society")
    block_id = create_block(client, society_id, "A")
    flat_1 = create_flat(client, block_id, "101")
    flat_2 = create_flat(client, block_id, "102")
    flat_3 = create_flat(client, block_id, "103")

    create_bill(client, flat_1, "2026-01-01", "0.10")
    create_bill(client, flat_2, "2026-01-01", "0.20")
    create_bill(client, flat_3, "2026-01-01", "100.05")
    paid_bill = create_bill(client, flat_1, "2026-02-01", "75.55")
    assert client.post(f"/api/bills/{paid_bill['id']}/pay").status_code == 200

    response = client.get(f"/api/societies/{society_id}/dashboard")
    assert response.status_code == 200
    dashboard = response.json()
    assert dashboard["paid_bill_count"] == 1
    assert dashboard["unpaid_bill_count"] == 3
    assert Decimal(str(dashboard["outstanding_dues"])) == Decimal("100.35")
    assert dashboard["outstanding_dues"] == "100.35"
    assert dashboard["billing_period_scope"] == "all_months"


def test_dashboard_upcoming_events_timezone_order_and_limit(client: TestClient) -> None:
    society_id = create_society(client, "Events Dashboard Society")
    now = datetime.now(timezone.utc)
    ist = timezone(timedelta(hours=5, minutes=30))

    # Past event expressed in +05:30 offset must be excluded
    create_event(
        client,
        society_id,
        "Past IST event",
        (now - timedelta(minutes=30)).astimezone(ist),
    )

    # Create 6 future events out of order, mixing UTC and +05:30 offsets
    event_6 = create_event(client, society_id, "Event 6", now + timedelta(hours=6))
    event_2 = create_event(
        client,
        society_id,
        "Event 2 IST",
        (now + timedelta(hours=2)).astimezone(ist),
    )
    event_5 = create_event(client, society_id, "Event 5", now + timedelta(hours=5))
    event_1 = create_event(client, society_id, "Event 1", now + timedelta(hours=1))
    event_4 = create_event(client, society_id, "Event 4", now + timedelta(hours=4))
    event_3 = create_event(
        client,
        society_id,
        "Event 3 IST",
        (now + timedelta(hours=3)).astimezone(ist),
    )

    response = client.get(f"/api/societies/{society_id}/dashboard")
    assert response.status_code == 200
    events = response.json()["upcoming_events"]
    assert [event["id"] for event in events] == [
        event_1["id"],
        event_2["id"],
        event_3["id"],
        event_4["id"],
        event_5["id"],
    ]
    assert event_6["id"] not in [event["id"] for event in events]
    assert all(event["start_time"].endswith("Z") for event in events)


def test_empty_dashboard_returns_zero_values_and_missing_society_returns_404(
    client: TestClient,
) -> None:
    society_id = create_society(client, "Empty Dashboard Society")
    response = client.get(f"/api/societies/{society_id}/dashboard")
    assert response.status_code == 200
    dashboard = response.json()
    assert dashboard == {
        "society_id": society_id,
        "total_blocks": 0,
        "total_flats": 0,
        "flat_counts_by_status": {
            "occupied": 0,
            "rented": 0,
            "empty": 0,
        },
        "distinct_resident_count": 0,
        "distinct_owner_count": 0,
        "paid_bill_count": 0,
        "unpaid_bill_count": 0,
        "outstanding_dues": "0.00",
        "billing_period_scope": "all_months",
        "complaint_counts_by_status": {
            "open": 0,
            "in_progress": 0,
            "resolved": 0,
        },
        "pending_task_count": 0,
        "completed_task_count": 0,
        "upcoming_events": [],
    }
    assert client.get("/api/societies/9999/dashboard").status_code == 404
    assert client.get("/api/societies/0/dashboard").status_code == 422
    assert client.get("/api/societies/-1/dashboard").status_code == 422


def test_empty_block_is_counted_without_flats(client: TestClient) -> None:
    society_id = create_society(client, "Empty Block Society")
    create_block(client, society_id, "Block Without Flats")

    response = client.get(f"/api/societies/{society_id}/dashboard")
    assert response.status_code == 200
    dashboard = response.json()
    assert dashboard["total_blocks"] == 1
    assert dashboard["total_flats"] == 0
    assert dashboard["flat_counts_by_status"] == {
        "occupied": 0,
        "rented": 0,
        "empty": 0,
    }


def test_dashboard_route_registered_with_expected_openapi_schema(
    client: TestClient,
) -> None:
    openapi = client.get("/openapi.json").json()
    path = "/api/societies/{society_id}/dashboard"
    assert path in openapi["paths"]
    operation = openapi["paths"][path]["get"]
    assert "Dashboard" in operation["tags"]
    assert "200" in operation["responses"]
    schema_ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
    schema_name = schema_ref.rsplit("/", maxsplit=1)[-1]
    assert schema_name == "SocietyDashboardRead"
    schema = openapi["components"]["schemas"][schema_name]
    assert set(schema["properties"].keys()) == set(
        SocietyDashboardRead.model_fields.keys()
    )
    assert schema["additionalProperties"] is False
    assert "all_months" in operation["description"]
    assert "start_time >= current UTC time" in operation["description"]
