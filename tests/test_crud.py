from unittest.mock import Mock

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.crud import (
    create_block,
    create_flat,
    create_flat_membership,
    create_society,
    delete_block,
    delete_flat,
    delete_society,
    get_blocks,
    get_flat_memberships,
    get_flats,
    get_societies,
    get_society,
    get_user,
    get_user_by_email,
    list_blocks,
    list_blocks_by_society,
    list_flats_by_block,
    list_flats,
    list_memberships_by_flat,
    list_memberships_by_user,
    list_societies,
    list_users,
    update_block,
    update_flat,
    update_society,
    update_user,
)
from app.crud.base import commit_and_refresh
from app.database import Base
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
    BlockUpdate,
    FlatCreate,
    FlatMembershipCreate,
    FlatUpdate,
    SocietyCreate,
    SocietyUpdate,
    UserUpdate,
)


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    if dbapi_connection.__class__.__module__.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with testing_session() as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


def society_payload(name: str = "Green Acres") -> SocietyCreate:
    return SocietyCreate(
        name=name,
        address="10 Garden Road",
        city="Pune",
        pincode="411001",
    )


def test_society_crud(db: Session) -> None:
    society = create_society(db, society_payload())
    assert society.id > 0
    assert get_society(db, society.id) == society
    assert get_society(db, society.id + 100) is None

    create_society(db, society_payload("Silver Heights"))
    societies = list_societies(db)
    assert [item.name for item in societies] == ["Green Acres", "Silver Heights"]

    updated = update_society(
        db,
        society.id,
        SocietyUpdate(name="New Acres", city="Mumbai"),
    )
    assert updated is not None
    assert updated.name == "New Acres"
    assert updated.city == "Mumbai"
    assert updated.address == "10 Garden Road"

    deleted = delete_society(db, society.id)
    assert deleted is not None
    assert get_society(db, society.id) is None


def test_block_crud_and_missing_society(db: Session) -> None:
    society = create_society(db, society_payload())
    block = create_block(db, BlockCreate(name="A", society_id=society.id))
    assert block is not None
    assert block.society_id == society.id
    assert list_blocks_by_society(db, society.id) == [block]

    assert create_block(db, BlockCreate(name="B", society_id=9999)) is None
    updated = update_block(db, block.id, BlockUpdate(name="Tower A"))
    assert updated is not None
    assert updated.name == "Tower A"
    assert list_blocks(db)[0].name == "Tower A"


def test_flat_crud_default_duplicate_and_missing_block(db: Session) -> None:
    society = create_society(db, society_payload())
    block = create_block(db, BlockCreate(name="A", society_id=society.id))
    assert block is not None

    flat = create_flat(db, FlatCreate(flat_number="101", block_id=block.id))
    assert flat is not None
    assert flat.status is FlatStatus.EMPTY
    assert list_flats_by_block(db, block.id) == [flat]
    assert create_flat(db, FlatCreate(flat_number="201", block_id=9999)) is None

    updated = update_flat(db, flat.id, FlatUpdate(flat_number="102", status=FlatStatus.RENTED))
    assert updated is not None
    assert updated.flat_number == "102"
    assert updated.status is FlatStatus.RENTED

    create_flat(db, FlatCreate(flat_number="103", block_id=block.id))
    with pytest.raises(IntegrityError):
        create_flat(db, FlatCreate(flat_number="103", block_id=block.id))
    assert create_society(db, society_payload("After rollback")).id > 0


def test_user_read_and_partial_updates(db: Session) -> None:
    user = User(
        full_name="A Resident",
        email="resident@example.com",
        phone="12345",
        hashed_password="test-only-not-a-credential",
        role=UserRole.RESIDENT,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    assert get_user(db, user.id) == user
    assert get_user_by_email(db, "resident@example.com") == user
    assert get_user_by_email(db, "missing@example.com") is None

    updated = update_user(db, user.id, UserUpdate(full_name="New Name"))
    assert updated is not None
    assert updated.full_name == "New Name"
    assert updated.phone == "12345"

    updated = update_user(db, user.id, UserUpdate(phone=None))
    assert updated is not None
    assert updated.phone is None
    assert updated.full_name == "New Name"


def test_membership_crud_missing_records_and_duplicate(db: Session) -> None:
    society = create_society(db, society_payload())
    block = create_block(db, BlockCreate(name="A", society_id=society.id))
    assert block is not None
    flat = create_flat(db, FlatCreate(flat_number="101", block_id=block.id))
    assert flat is not None
    user = User(
        full_name="A Resident",
        email="owner@example.com",
        hashed_password="test-only-not-a-credential",
        role=UserRole.RESIDENT,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    payload = FlatMembershipCreate(
        flat_id=flat.id,
        user_id=user.id,
        membership_type=MembershipType.OWNER,
    )
    membership = create_flat_membership(db, payload)
    assert membership is not None
    assert list_memberships_by_flat(db, flat.id) == [membership]
    assert list_memberships_by_user(db, user.id) == [membership]

    assert create_flat_membership(
        db,
        FlatMembershipCreate(
            flat_id=9999,
            user_id=user.id,
            membership_type=MembershipType.RESIDENT,
        ),
    ) is None
    with pytest.raises(IntegrityError):
        create_flat_membership(db, payload)


def test_delete_society_with_blocks_rolls_back_and_preserves_dependents(
    db: Session,
) -> None:
    society = create_society(db, society_payload())
    block = create_block(db, BlockCreate(name="A", society_id=society.id))
    assert block is not None

    with pytest.raises(IntegrityError):
        delete_society(db, society.id)

    db.expire_all()
    assert db.get(Society, society.id) is not None
    persisted_block = db.get(Block, block.id)
    assert persisted_block is not None
    assert persisted_block.society_id == society.id
    assert db.scalar(select(1)) == 1


def test_delete_block_with_flats_rolls_back_and_preserves_dependents(
    db: Session,
) -> None:
    society = create_society(db, society_payload())
    block = create_block(db, BlockCreate(name="A", society_id=society.id))
    assert block is not None
    flat = create_flat(db, FlatCreate(flat_number="101", block_id=block.id))
    assert flat is not None

    with pytest.raises(IntegrityError):
        delete_block(db, block.id)

    db.expire_all()
    assert db.get(Block, block.id) is not None
    persisted_flat = db.get(Flat, flat.id)
    assert persisted_flat is not None
    assert persisted_flat.block_id == block.id
    assert db.scalar(select(1)) == 1


def test_delete_flat_with_memberships_rolls_back_and_preserves_dependents(
    db: Session,
) -> None:
    society = create_society(db, society_payload())
    block = create_block(db, BlockCreate(name="A", society_id=society.id))
    assert block is not None
    flat = create_flat(db, FlatCreate(flat_number="101", block_id=block.id))
    assert flat is not None
    user = User(
        full_name="A Resident",
        email="resident@example.com",
        hashed_password="test-only-not-a-credential",
        role=UserRole.RESIDENT,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    membership = create_flat_membership(
        db,
        FlatMembershipCreate(
            flat_id=flat.id,
            user_id=user.id,
            membership_type=MembershipType.OWNER,
        ),
    )
    assert membership is not None

    with pytest.raises(IntegrityError):
        delete_flat(db, flat.id)

    db.expire_all()
    assert db.get(Flat, flat.id) is not None
    persisted_membership = db.get(FlatMembership, membership.id)
    assert persisted_membership is not None
    assert persisted_membership.flat_id == flat.id
    assert db.scalar(select(1)) == 1


def test_refresh_failure_does_not_attempt_to_undo_committed_write(
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    society = Society(
        name="Committed Society",
        address="10 Garden Road",
        city="Pune",
        pincode="411001",
    )
    db.add(society)
    rollback = Mock()
    monkeypatch.setattr(db, "rollback", rollback)
    monkeypatch.setattr(
        db,
        "refresh",
        Mock(side_effect=RuntimeError("refresh failed")),
    )

    with pytest.raises(RuntimeError, match="refresh failed"):
        commit_and_refresh(db, society)

    rollback.assert_not_called()
    assert db.scalar(
        select(Society.id).where(Society.name == "Committed Society")
    ) == society.id


@pytest.mark.parametrize(
    "list_function,args",
    [
        (list_societies, ()),
        (get_societies, ()),
        (list_blocks, ()),
        (get_blocks, ()),
        (list_blocks_by_society, (1,)),
        (list_flats_by_block, (1,)),
        (list_flats, ()),
        (get_flats, ()),
        (list_memberships_by_flat, (1,)),
        (list_memberships_by_user, (1,)),
        (get_flat_memberships, ()),
        (list_users, ()),
    ],
)
@pytest.mark.parametrize("pagination_parameter", ["skip", "limit"])
def test_list_operations_reject_negative_pagination(
    db: Session,
    list_function,
    args: tuple[object, ...],
    pagination_parameter: str,
) -> None:
    with pytest.raises(ValueError, match=f"{pagination_parameter} must be non-negative"):
        list_function(db, *args, **{pagination_parameter: -1})
