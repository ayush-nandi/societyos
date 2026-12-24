from unittest.mock import Mock

import pytest

from app import database, dependencies


def test_get_db_yields_and_closes_session(monkeypatch: pytest.MonkeyPatch) -> None:
    session = Mock()
    monkeypatch.setattr(database, "SessionLocal", lambda: session)

    db_generator = dependencies.get_db()
    assert next(db_generator) is session
    with pytest.raises(StopIteration):
        next(db_generator)

    session.close.assert_called_once_with()


def test_get_db_closes_session_after_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    session = Mock()
    monkeypatch.setattr(database, "SessionLocal", lambda: session)

    db_generator = dependencies.get_db()
    assert next(db_generator) is session
    with pytest.raises(RuntimeError, match="request failed"):
        db_generator.throw(RuntimeError("request failed"))

    session.close.assert_called_once_with()
