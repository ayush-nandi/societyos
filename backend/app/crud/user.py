import hashlib
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User, UserRole
from app.schemas import UserCreate, UserUpdate

from .base import commit_and_refresh, validate_pagination


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    iterations = 600_000
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def create_user(db: Session, user: UserCreate) -> User:
    """Create a resident profile, storing only a salted password hash."""
    db_user = User(
        full_name=user.full_name,
        email=str(user.email),
        phone=user.phone,
        hashed_password=_hash_password(user.password),
        role=UserRole.RESIDENT,
    )
    db.add(db_user)
    return commit_and_refresh(db, db_user)


def get_user(db: Session, user_id: int) -> User | None:
    """Return a user by ID, or None when the record does not exist."""
    return db.get(User, user_id)


def get_user_by_email(db: Session, email: str) -> User | None:
    """Return a user by email, or None when no matching record exists."""
    statement = select(User).where(User.email == email)
    return db.scalars(statement).first()


def list_users(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    *,
    email: str | None = None,
    role: UserRole | None = None,
) -> list[User]:
    """Return users ordered by ID with optional exact email and role filters."""
    validate_pagination(skip, limit)
    statement = select(User)
    if email is not None:
        statement = statement.where(User.email == email)
    if role is not None:
        statement = statement.where(User.role == role)
    statement = statement.order_by(User.id).offset(skip).limit(limit)
    return list(db.scalars(statement).all())


def update_user(db: Session, user_id: int, user: UserUpdate) -> User | None:
    """Apply permitted profile fields, preserving explicit phone=null updates."""
    db_user = get_user(db, user_id)
    if db_user is None:
        return None

    for field, value in user.model_dump(exclude_unset=True).items():
        setattr(db_user, field, value)
    return commit_and_refresh(db, db_user)
