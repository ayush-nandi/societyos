from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models import (
    Block,
    Flat,
    FlatMembership,
    FlatStatus,
    MembershipType,
    Society,
    User,
    UserRole,
)
from app.schemas import (
    BlockCreate,
    BlockRead,
    BlockUpdate,
    FlatCreate,
    FlatMembershipCreate,
    FlatMembershipRead,
    FlatRead,
    FlatUpdate,
    SocietyCreate,
    SocietyRead,
    SocietyUpdate,
    UserCreate,
    UserRead,
    UserUpdate,
)


def test_valid_society_creation_and_whitespace_stripping() -> None:
    society = SocietyCreate(
        name="  Green Acres ",
        address="  10 Garden Road ",
        city=" Pune ",
        pincode=" 411001 ",
    )

    assert society.model_dump() == {
        "name": "Green Acres",
        "address": "10 Garden Road",
        "city": "Pune",
        "pincode": "411001",
    }


def test_society_create_requires_all_fields() -> None:
    with pytest.raises(ValidationError):
        SocietyCreate(name="Green Acres")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", ""),
        ("name", "   "),
        ("address", " "),
        ("city", "\t"),
        ("pincode", ""),
    ],
)
def test_society_rejects_empty_required_text(field: str, value: str) -> None:
    payload = {
        "name": "Green Acres",
        "address": "10 Garden Road",
        "city": "Pune",
        "pincode": "411001",
    }
    payload[field] = value

    with pytest.raises(ValidationError):
        SocietyCreate(**payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("name", "n" * 151),
        ("address", "a" * 256),
        ("city", "c" * 101),
        ("pincode", "1" * 11),
    ],
)
def test_society_rejects_values_over_column_lengths(field: str, value: str) -> None:
    payload = {
        "name": "Green Acres",
        "address": "10 Garden Road",
        "city": "Pune",
        "pincode": "411001",
    }
    payload[field] = value

    with pytest.raises(ValidationError):
        SocietyCreate(**payload)


def test_invalid_email_and_short_password_are_rejected() -> None:
    with pytest.raises(ValidationError):
        UserCreate(full_name="A Resident", email="not-an-email", password="password123")
    with pytest.raises(ValidationError):
        UserCreate(full_name="A Resident", email="resident@example.com", password="short")


@pytest.mark.parametrize(
    ("schema", "payload"),
    [
        (FlatCreate, {"flat_number": "101", "block_id": 1, "status": "vacant"}),
        (
            FlatMembershipCreate,
            {"flat_id": 1, "user_id": 1, "membership_type": "tenant"},
        ),
    ],
)
def test_invalid_enum_values_are_rejected(schema, payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        schema(**payload)


@pytest.mark.parametrize(
    ("schema", "payload"),
    [
        (BlockCreate, {"name": "A", "society_id": 0}),
        (FlatCreate, {"flat_number": "101", "block_id": -1}),
        (
            FlatMembershipCreate,
            {"flat_id": 0, "user_id": 1, "membership_type": "owner"},
        ),
    ],
)
def test_foreign_key_ids_must_be_positive(schema, payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        schema(**payload)


@pytest.mark.parametrize(
    ("schema", "payload"),
    [
        (SocietyUpdate, {}),
        (BlockUpdate, {}),
        (FlatUpdate, {}),
        (UserUpdate, {}),
    ],
)
def test_update_schemas_allow_all_fields_to_be_omitted(schema, payload: dict[str, object]) -> None:
    assert schema(**payload).model_dump(exclude_unset=True) == {}


def test_update_schemas_distinguish_omitted_and_explicit_null_values() -> None:
    assert SocietyUpdate(name="New Name").model_dump(exclude_unset=True) == {
        "name": "New Name"
    }
    with pytest.raises(ValidationError):
        SocietyUpdate(name=None)
    with pytest.raises(ValidationError):
        BlockUpdate(name=None)
    with pytest.raises(ValidationError):
        FlatUpdate(status=None)
    with pytest.raises(ValidationError):
        UserUpdate(full_name=None)

    assert UserUpdate(phone=None).model_dump(exclude_unset=True) == {"phone": None}


def test_schemas_reject_unexpected_fields_and_server_managed_create_fields() -> None:
    with pytest.raises(ValidationError):
        SocietyCreate(
            id=1,
            name="Green Acres",
            address="10 Garden Road",
            city="Pune",
            pincode="411001",
        )
    with pytest.raises(ValidationError):
        UserCreate(
            full_name="A Resident",
            email="resident@example.com",
            password="password123",
            role="admin",
        )
    with pytest.raises(ValidationError):
        UserUpdate(role="admin")


def test_flat_create_defaults_to_empty_status_and_cannot_move_block_on_update() -> None:
    flat = FlatCreate(flat_number=" 101 ", block_id=2)

    assert flat.flat_number == "101"
    assert flat.status is FlatStatus.EMPTY
    with pytest.raises(ValidationError):
        FlatUpdate(block_id=3)


def test_user_read_excludes_password_fields_and_serializes_orm_instance() -> None:
    user = User(
        id=1,
        full_name="A Resident",
        email="resident@example.com",
        phone=None,
        hashed_password="must-not-leak",
        role=UserRole.RESIDENT,
        created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )
    serialized = UserRead.model_validate(user)

    assert serialized.model_dump() == {
        "id": 1,
        "full_name": "A Resident",
        "email": "resident@example.com",
        "phone": None,
        "role": UserRole.RESIDENT,
        "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
    }
    assert "password" not in UserRead.model_fields
    assert "hashed_password" not in UserRead.model_fields


@pytest.mark.parametrize(
    ("schema", "instance"),
    [
        (
            SocietyRead,
            Society(id=1, name="Green Acres", address="10 Garden Road", city="Pune", pincode="411001"),
        ),
        (BlockRead, Block(id=1, name="A", society_id=1)),
        (FlatRead, Flat(id=1, flat_number="101", block_id=1, status=FlatStatus.EMPTY)),
        (
            FlatMembershipRead,
            FlatMembership(id=1, flat_id=1, user_id=1, membership_type=MembershipType.OWNER),
        ),
    ],
)
def test_read_schemas_serialize_orm_instances(schema, instance) -> None:
    assert schema.model_validate(instance)
