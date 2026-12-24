from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.crud import get_user_by_email
from app.models import User, UserRole


def user_payload(
    email: str,
    *,
    full_name: str = "A Resident",
    phone: str | None = "1234567890",
    password: str = "resident-password",
) -> dict[str, str | None]:
    return {
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "password": password,
    }


def test_user_creation_retrieval_and_sensitive_fields(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    response = client.post(
        "/api/users/",
        json=user_payload("resident@example.com"),
    )
    assert response.status_code == 201
    profile = response.json()
    assert profile["full_name"] == "A Resident"
    assert profile["role"] == UserRole.RESIDENT.value
    assert "password" not in profile
    assert "hashed_password" not in profile

    with api_session_factory() as db:
        user = get_user_by_email(db, "resident@example.com")
        assert user is not None
        assert user.hashed_password != "resident-password"

    retrieved = client.get(f"/api/users/{profile['id']}")
    assert retrieved.status_code == 200
    assert retrieved.json() == profile
    assert client.get("/api/users/9999").status_code == 404
    assert client.patch("/api/users/9999", json={"full_name": "Missing"}).status_code == 404


def test_user_list_filters_pagination_and_profile_updates(
    client: TestClient,
    api_session_factory: sessionmaker[Session],
) -> None:
    first = client.post(
        "/api/users/",
        json=user_payload("first@example.com", full_name="First Resident"),
    )
    second = client.post(
        "/api/users/",
        json=user_payload("second@example.com", full_name="Second Resident"),
    )
    third = client.post(
        "/api/users/",
        json=user_payload("third@example.com", full_name="Third Resident"),
    )
    assert [first.status_code, second.status_code, third.status_code] == [201, 201, 201]

    with api_session_factory() as db:
        db.add(
            User(
                full_name="Society Admin",
                email="admin@example.com",
                hashed_password="test-only-not-a-credential",
                role=UserRole.ADMIN,
            )
        )
        db.commit()

    page = client.get("/api/users/", params={"skip": 1, "limit": 1})
    assert page.status_code == 200
    assert [user["email"] for user in page.json()] == ["second@example.com"]
    residents = client.get("/api/users/", params={"role": "resident"})
    assert residents.status_code == 200
    assert len(residents.json()) == 3
    admins = client.get("/api/users/", params={"role": "admin"})
    assert [user["email"] for user in admins.json()] == ["admin@example.com"]
    email_filter = client.get(
        "/api/users/",
        params={"email": "third@example.com"},
    )
    assert [user["email"] for user in email_filter.json()] == ["third@example.com"]
    assert client.get("/api/users/", params={"role": "invalid"}).status_code == 422
    assert client.get("/api/users/", params={"email": "invalid"}).status_code == 422
    assert client.get("/api/users/", params={"skip": -1}).status_code == 422
    assert client.get("/api/users/", params={"limit": 101}).status_code == 422

    user_id = first.json()["id"]
    updated = client.patch(
        f"/api/users/{user_id}",
        json={"full_name": "Updated Resident", "phone": None},
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Updated Resident"
    assert updated.json()["phone"] is None
    assert updated.json()["email"] == "first@example.com"

    assert client.patch(
        f"/api/users/{user_id}",
        json={"role": "admin"},
    ).status_code == 422
    assert client.patch(
        f"/api/users/{user_id}",
        json={"email": "changed@example.com"},
    ).status_code == 422


def test_user_creation_rejects_invalid_and_duplicate_profiles(
    client: TestClient,
) -> None:
    assert client.post(
        "/api/users/",
        json=user_payload("invalid@example.com", password="short"),
    ).status_code == 422
    assert client.post(
        "/api/users/",
        json=user_payload("invalid-email"),
    ).status_code == 422
    assert client.post(
        "/api/users/",
        json={
            **user_payload("admin@example.com"),
            "role": "admin",
        },
    ).status_code == 422

    assert client.post(
        "/api/users/",
        json=user_payload("duplicate@example.com"),
    ).status_code == 201
    duplicate = client.post(
        "/api/users/",
        json=user_payload("duplicate@example.com", full_name="Duplicate"),
    )
    assert duplicate.status_code == 409
    assert client.post(
        "/api/users/",
        json=user_payload("after-duplicate@example.com"),
    ).status_code == 201
