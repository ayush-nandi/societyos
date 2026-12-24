from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import FlatMembership, MembershipType, User, UserRole

if TYPE_CHECKING:
    from fastapi.testclient import TestClient


@pytest.fixture
def api_session_factory() -> Iterator[sessionmaker[Session]]:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    try:
        yield factory
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def client(api_session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    from fastapi.testclient import TestClient

    existing_overrides = app.dependency_overrides.copy()

    def override_get_db() -> Iterator[Session]:
        with api_session_factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(existing_overrides)


@pytest.fixture
def add_membership() -> Callable[[sessionmaker[Session], int], None]:
    def add(
        session_factory: sessionmaker[Session],
        flat_id: int,
    ) -> None:
        with session_factory() as db:
            user = User(
                full_name="API Test Resident",
                email="api-test-resident@example.com",
                hashed_password="test-only-not-a-credential",
                role=UserRole.RESIDENT,
            )
            db.add(user)
            db.flush()
            db.add(
                FlatMembership(
                    flat_id=flat_id,
                    user_id=user.id,
                    membership_type=MembershipType.OWNER,
                )
            )
            db.commit()

    return add
