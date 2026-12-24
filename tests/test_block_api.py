from fastapi.testclient import TestClient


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


def test_block_crud_filter_parent_validation_and_reassignment(
    client: TestClient,
) -> None:
    society_id = create_society(client, "Green Acres")
    other_society_id = create_society(client, "Silver Heights")

    assert client.post(
        "/api/blocks/",
        json={"name": "Missing Parent", "society_id": 9999},
    ).status_code == 404

    created = client.post(
        "/api/blocks/",
        json={"name": "A", "society_id": society_id},
    )
    assert created.status_code == 201
    block = created.json()
    other_block = client.post(
        "/api/blocks/",
        json={"name": "B", "society_id": other_society_id},
    ).json()

    all_blocks = client.get("/api/blocks/")
    assert all_blocks.status_code == 200
    assert len(all_blocks.json()) == 2
    filtered = client.get("/api/blocks/", params={"society_id": society_id})
    assert [item["id"] for item in filtered.json()] == [block["id"]]
    assert client.get("/api/blocks/", params={"society_id": 0}).status_code == 422

    assert client.get(f"/api/blocks/{block['id']}").status_code == 200
    assert client.get("/api/blocks/9999").status_code == 404

    updated = client.patch(f"/api/blocks/{block['id']}", json={"name": "Tower A"})
    assert updated.status_code == 200
    assert updated.json()["name"] == "Tower A"
    assert updated.json()["society_id"] == society_id
    assert client.patch(
        f"/api/blocks/{block['id']}",
        json={"society_id": other_society_id},
    ).status_code == 422
    assert client.patch("/api/blocks/9999", json={"name": "Missing"}).status_code == 404

    deleted = client.delete(f"/api/blocks/{other_block['id']}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.delete("/api/blocks/9999").status_code == 404


def test_block_delete_with_flats_returns_conflict_and_keeps_records(
    client: TestClient,
) -> None:
    society_id = create_society(client, "Green Acres")
    block = client.post(
        "/api/blocks/",
        json={"name": "A", "society_id": society_id},
    ).json()
    flat = client.post(
        "/api/flats/",
        json={"flat_number": "101", "block_id": block["id"]},
    )
    assert flat.status_code == 201

    failed_delete = client.delete(f"/api/blocks/{block['id']}")
    assert failed_delete.status_code == 409
    assert client.get(f"/api/blocks/{block['id']}").status_code == 200
    assert client.get(f"/api/flats/{flat.json()['id']}").status_code == 200
