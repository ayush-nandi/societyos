from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models import MaintenanceBill, PaymentStatus


def create_flat(client: TestClient, name: str = "Billing Society") -> tuple[int, int]:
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
    return society.json()["id"], flat.json()["id"]


def bill_payload(
    flat_id: int,
    billing_month: str = "2026-01-01",
    amount: str = "125.50",
) -> dict[str, int | str]:
    return {
        "flat_id": flat_id,
        "billing_month": billing_month,
        "amount": amount,
        "payment_status": "unpaid",
    }


def test_bill_creation_duplicate_conflict_and_database_values(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    _society_id, flat_id = create_flat(client)
    created = client.post("/api/bills/", json=bill_payload(flat_id))
    assert created.status_code == 201
    bill = created.json()
    assert bill["payment_status"] == "unpaid"
    assert bill["billing_month"] == "2026-01-01"
    assert Decimal(str(bill["amount"])) == Decimal("125.50")

    with api_session_factory() as db:
        stored = db.get(MaintenanceBill, bill["id"])
        assert stored is not None
        assert stored.flat_id == flat_id
        assert stored.amount == Decimal("125.50")
        assert stored.payment_status is PaymentStatus.UNPAID
        assert stored.payment_date is None

    duplicate = client.post("/api/bills/", json=bill_payload(flat_id))
    assert duplicate.status_code == 409
    next_month = client.post(
        "/api/bills/",
        json=bill_payload(flat_id, "2026-02-01"),
    )
    assert next_month.status_code == 201


def test_bill_validation_and_missing_flat(client: TestClient) -> None:
    assert client.post("/api/bills/", json=bill_payload(9999)).status_code == 404
    assert client.post(
        "/api/bills/",
        json=bill_payload(1, amount="0"),
    ).status_code == 422
    assert client.post(
        "/api/bills/",
        json=bill_payload(1, amount="-1.00"),
    ).status_code == 422
    assert client.post(
        "/api/bills/",
        json=bill_payload(1, amount="1.001"),
    ).status_code == 422
    assert client.post(
        "/api/bills/",
        json=bill_payload(1, billing_month="2026-01-15"),
    ).status_code == 422
    assert client.post(
        "/api/bills/",
        json={**bill_payload(1), "payment_status": "paid"},
    ).status_code == 422


def test_payment_once_history_and_outstanding_dues_are_persisted(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    society_id, flat_id = create_flat(client)
    unpaid_flat = client.post(
        "/api/flats/",
        json={"flat_number": "102", "block_id": 1},
    )
    assert unpaid_flat.status_code == 201
    unpaid_flat_id = unpaid_flat.json()["id"]
    bill = client.post("/api/bills/", json=bill_payload(flat_id))
    second_bill = client.post(
        "/api/bills/",
        json=bill_payload(unpaid_flat_id, amount="40.00"),
    )
    assert [bill.status_code, second_bill.status_code] == [201, 201]

    paid = client.post(f"/api/bills/{bill.json()['id']}/pay")
    assert paid.status_code == 200
    assert paid.json()["payment_status"] == "paid"
    assert paid.json()["payment_date"] == date.today().isoformat()
    with api_session_factory() as db:
        stored = db.get(MaintenanceBill, bill.json()["id"])
        assert stored is not None
        assert stored.payment_status is PaymentStatus.PAID
        assert stored.payment_date == date.today()

    assert client.post(f"/api/bills/{bill.json()['id']}/pay").status_code == 409
    history = client.get(f"/api/flats/{flat_id}/payment-history")
    assert history.status_code == 200
    assert [item["id"] for item in history.json()] == [bill.json()["id"]]
    assert client.get("/api/flats/9999/payment-history").status_code == 404

    dues = client.get(f"/api/societies/{society_id}/billing/outstanding")
    assert dues.status_code == 200
    assert Decimal(str(dues.json()["outstanding_amount"])) == Decimal("40.00")
    assert client.get("/api/societies/9999/billing/outstanding").status_code == 404
    with api_session_factory() as db:
        unpaid_bills = db.scalars(
            select(MaintenanceBill).where(
                MaintenanceBill.payment_status == PaymentStatus.UNPAID
            )
        ).all()
        assert [item.id for item in unpaid_bills] == [second_bill.json()["id"]]


def test_bill_list_filters_pagination_and_society_isolation(client: TestClient) -> None:
    society_id, flat_id = create_flat(client, "Society One")
    other_society_id, other_flat_id = create_flat(client, "Society Two")
    first = client.post("/api/bills/", json=bill_payload(flat_id))
    second = client.post(
        "/api/bills/",
        json=bill_payload(flat_id, "2026-02-01", "30.00"),
    )
    other = client.post(
        "/api/bills/",
        json=bill_payload(other_flat_id, "2026-01-01", "70.00"),
    )
    assert [first.status_code, second.status_code, other.status_code] == [201, 201, 201]
    assert client.post(f"/api/bills/{first.json()['id']}/pay").status_code == 200

    assert [
        item["id"]
        for item in client.get(
            "/api/bills/",
            params={"society_id": society_id},
        ).json()
    ] == [second.json()["id"], first.json()["id"]]
    assert [
        item["id"]
        for item in client.get("/api/bills/", params={"flat_id": flat_id}).json()
    ] == [second.json()["id"], first.json()["id"]]
    assert [
        item["id"]
        for item in client.get(
            "/api/bills/",
            params={"billing_month": "2026-01-01", "payment_status": "paid"},
        ).json()
    ] == [first.json()["id"]]
    page = client.get(
        "/api/bills/",
        params={"society_id": other_society_id, "skip": 0, "limit": 1},
    )
    assert [item["id"] for item in page.json()] == [other.json()["id"]]
    assert client.get("/api/bills/", params={"billing_month": "2026-01-15"}).status_code == 422
    assert client.get("/api/bills/", params={"payment_status": "invalid"}).status_code == 422
    assert client.get("/api/bills/", params={"skip": -1}).status_code == 422
