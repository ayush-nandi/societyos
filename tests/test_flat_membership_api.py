from fastapi.testclient import TestClient


def create_flat(client: TestClient) -> tuple[int, int]:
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
    flat = client.post(
        "/api/flats/",
        json={"flat_number": "101", "block_id": block.json()["id"]},
    )
    assert flat.status_code == 201
    return block.json()["id"], flat.json()["id"]


def create_user(client: TestClient, email: str) -> int:
    response = client.post(
        "/api/users/",
        json={
            "full_name": "A Resident",
            "email": email,
            "password": "resident-password",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


def membership_payload(
    flat_id: int,
    user_id: int,
    membership_type: str,
) -> dict[str, int | str]:
    return {
        "flat_id": flat_id,
        "user_id": user_id,
        "membership_type": membership_type,
    }


def test_assign_list_update_and_remove_memberships(client: TestClient) -> None:
    _block_id, flat_id = create_flat(client)
    owner_id = create_user(client, "owner@example.com")
    resident_id = create_user(client, "resident@example.com")

    owner = client.post(
        "/api/flat-memberships/",
        json=membership_payload(flat_id, owner_id, "owner"),
    )
    resident = client.post(
        "/api/flat-memberships/",
        json=membership_payload(flat_id, resident_id, "resident"),
    )
    assert owner.status_code == 201
    assert resident.status_code == 201
    owner_membership = owner.json()
    resident_membership = resident.json()

    by_flat = client.get(f"/api/flats/{flat_id}/memberships")
    assert by_flat.status_code == 200
    assert {item["membership_type"] for item in by_flat.json()} == {"owner", "resident"}
    by_user = client.get(f"/api/users/{owner_id}/memberships")
    assert by_user.status_code == 200
    assert [item["id"] for item in by_user.json()] == [owner_membership["id"]]

    retrieved = client.get(
        f"/api/flat-memberships/{owner_membership['id']}",
    )
    assert retrieved.status_code == 200
    updated = client.patch(
        f"/api/flat-memberships/{owner_membership['id']}",
        json={"membership_type": "resident"},
    )
    assert updated.status_code == 200
    assert updated.json()["membership_type"] == "resident"

    removed = client.delete(
        f"/api/flat-memberships/{resident_membership['id']}",
    )
    assert removed.status_code == 204
    assert removed.content == b""
    assert client.get(
        f"/api/flat-memberships/{resident_membership['id']}",
    ).status_code == 404
    assert client.get(f"/api/users/{resident_id}").status_code == 200
    assert client.get(f"/api/flats/{flat_id}").status_code == 200


def test_membership_missing_references_duplicate_and_followup_request(
    client: TestClient,
) -> None:
    _block_id, flat_id = create_flat(client)
    user_id = create_user(client, "member@example.com")

    assert client.post(
        "/api/flat-memberships/",
        json=membership_payload(9999, user_id, "owner"),
    ).status_code == 404
    assert client.post(
        "/api/flat-memberships/",
        json=membership_payload(flat_id, 9999, "owner"),
    ).status_code == 404

    created = client.post(
        "/api/flat-memberships/",
        json=membership_payload(flat_id, user_id, "owner"),
    )
    assert created.status_code == 201
    owner_membership_id = created.json()["id"]
    assert client.post(
        "/api/flat-memberships/",
        json=membership_payload(flat_id, user_id, "owner"),
    ).status_code == 409
    resident = client.post(
        "/api/flat-memberships/",
        json=membership_payload(flat_id, user_id, "resident"),
    )
    assert resident.status_code == 201
    resident_membership_id = resident.json()["id"]

    by_flat = client.get(f"/api/flats/{flat_id}/memberships")
    assert by_flat.status_code == 200
    assert {
        item["id"]: item["membership_type"] for item in by_flat.json()
    } == {
        owner_membership_id: "owner",
        resident_membership_id: "resident",
    }

    conflicting_update = client.patch(
        f"/api/flat-memberships/{owner_membership_id}",
        json={"membership_type": "resident"},
    )
    assert conflicting_update.status_code == 409
    after_conflict = client.get(f"/api/flats/{flat_id}/memberships")
    assert after_conflict.status_code == 200
    assert {
        item["id"]: item["membership_type"] for item in after_conflict.json()
    } == {
        owner_membership_id: "owner",
        resident_membership_id: "resident",
    }

    removed_owner = client.delete(
        f"/api/flat-memberships/{owner_membership_id}",
    )
    assert removed_owner.status_code == 204
    assert removed_owner.content == b""
    after_delete = client.get(f"/api/flats/{flat_id}/memberships")
    assert after_delete.status_code == 200
    assert {
        item["id"]: item["membership_type"] for item in after_delete.json()
    } == {resident_membership_id: "resident"}
    assert client.get(
        f"/api/flat-memberships/{owner_membership_id}",
    ).status_code == 404


def test_membership_validation_and_missing_list_parents(client: TestClient) -> None:
    assert client.post(
        "/api/flat-memberships/",
        json={"flat_id": 1, "user_id": 1, "membership_type": "visitor"},
    ).status_code == 422
    assert client.post(
        "/api/flat-memberships/",
        json={"flat_id": 0, "user_id": 1, "membership_type": "owner"},
    ).status_code == 422
    assert client.patch(
        "/api/flat-memberships/1",
        json={"membership_type": None},
    ).status_code == 422
    assert client.patch(
        "/api/flat-memberships/1",
        json={"flat_id": 2},
    ).status_code == 422

    assert client.get("/api/flats/9999/memberships").status_code == 404
    assert client.get("/api/users/9999/memberships").status_code == 404
    assert client.get("/api/flat-memberships/9999").status_code == 404
    assert client.patch(
        "/api/flat-memberships/9999",
        json={"membership_type": "owner"},
    ).status_code == 404
    assert client.delete("/api/flat-memberships/9999").status_code == 404
