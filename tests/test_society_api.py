from fastapi.testclient import TestClient


def society_payload(name: str = "Green Acres") -> dict[str, str]:
    return {
        "name": name,
        "address": "10 Garden Road",
        "city": "Pune",
        "pincode": "411001",
    }


def test_society_crud_list_pagination_and_validation(client: TestClient) -> None:
    created = client.post("/api/societies/", json=society_payload())
    assert created.status_code == 201
    society = created.json()
    assert society["name"] == "Green Acres"

    second = client.post(
        "/api/societies/",
        json=society_payload("Silver Heights"),
    )
    assert second.status_code == 201

    listed = client.get("/api/societies/", params={"skip": 1, "limit": 1})
    assert listed.status_code == 200
    assert [item["name"] for item in listed.json()] == ["Silver Heights"]
    assert client.get("/api/societies/", params={"skip": -1}).status_code == 422
    assert client.get("/api/societies/", params={"limit": 101}).status_code == 422

    retrieved = client.get(f"/api/societies/{society['id']}")
    assert retrieved.status_code == 200
    assert retrieved.json()["id"] == society["id"]
    assert client.get("/api/societies/9999").status_code == 404

    updated = client.patch(
        f"/api/societies/{society['id']}",
        json={"city": "Mumbai"},
    )
    assert updated.status_code == 200
    assert updated.json()["city"] == "Mumbai"
    assert updated.json()["name"] == "Green Acres"
    assert client.patch("/api/societies/9999", json={"name": "Missing"}).status_code == 404

    assert client.post("/api/societies/", json={"name": "Incomplete"}).status_code == 422
    assert client.patch(
        f"/api/societies/{society['id']}",
        json={"unexpected": "field"},
    ).status_code == 422

    deleted = client.delete(f"/api/societies/{society['id']}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.delete("/api/societies/9999").status_code == 404


def test_society_delete_with_blocks_returns_conflict_and_keeps_records(
    client: TestClient,
) -> None:
    society = client.post("/api/societies/", json=society_payload()).json()
    block_response = client.post(
        "/api/blocks/",
        json={"name": "A", "society_id": society["id"]},
    )
    assert block_response.status_code == 201

    failed_delete = client.delete(f"/api/societies/{society['id']}")
    assert failed_delete.status_code == 409
    assert "conflicts" in failed_delete.json()["detail"]
    assert client.get(f"/api/societies/{society['id']}").status_code == 200
    assert client.get(f"/api/blocks/{block_response.json()['id']}").status_code == 200


def test_health_and_swagger_include_registered_routes(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    assert client.get("/docs").status_code == 200

    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/societies/" in paths
    assert "/api/blocks/" in paths
    assert "/api/flats/" in paths
