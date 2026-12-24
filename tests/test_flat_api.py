from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

def create_block(client: TestClient) -> int:
    society = client.post(
        "/api/societies/",
        json={
            "name": "Green Acres",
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
    return block.json()["id"]


def test_flat_crud_filter_parent_validation_duplicates_and_pagination(
    client: TestClient,
) -> None:
    block_id = create_block(client)
    assert client.post(
        "/api/flats/",
        json={"flat_number": "101", "block_id": 9999},
    ).status_code == 404

    created = client.post(
        "/api/flats/",
        json={"flat_number": "101", "block_id": block_id},
    )
    assert created.status_code == 201
    flat = created.json()
    assert flat["status"] == "empty"

    duplicate = client.post(
        "/api/flats/",
        json={"flat_number": "101", "block_id": block_id},
    )
    assert duplicate.status_code == 409
    assert client.post(
        "/api/flats/",
        json={"flat_number": "102", "block_id": block_id},
    ).status_code == 201

    all_flats = client.get("/api/flats/")
    assert all_flats.status_code == 200
    assert len(all_flats.json()) == 2
    filtered = client.get("/api/flats/", params={"block_id": block_id, "limit": 1})
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert client.get("/api/flats/", params={"skip": -1}).status_code == 422

    assert client.get(f"/api/flats/{flat['id']}").status_code == 200
    assert client.get("/api/flats/9999").status_code == 404
    updated = client.patch(
        f"/api/flats/{flat['id']}",
        json={"status": "occupied"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "occupied"
    assert client.patch(
        f"/api/flats/{flat['id']}",
        json={"block_id": block_id + 1},
    ).status_code == 422
    assert client.patch("/api/flats/9999", json={"flat_number": "missing"}).status_code == 404
    assert client.patch(
        f"/api/flats/{flat['id']}",
        json={"status": "invalid"},
    ).status_code == 422

    deleted = client.delete(f"/api/flats/{flat['id']}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.delete("/api/flats/9999").status_code == 404


def test_flat_delete_with_memberships_returns_conflict_and_keeps_records(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
    add_membership,
) -> None:
    block_id = create_block(client)
    flat = client.post(
        "/api/flats/",
        json={"flat_number": "101", "block_id": block_id},
    )
    assert flat.status_code == 201
    flat_id = flat.json()["id"]
    add_membership(api_session_factory, flat_id)

    failed_delete = client.delete(f"/api/flats/{flat_id}")
    assert failed_delete.status_code == 409
    assert client.get(f"/api/flats/{flat_id}").status_code == 200
