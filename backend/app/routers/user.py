from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import EmailStr
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import crud
from app.dependencies import get_db
from app.models import UserRole
from app.schemas import UserCreate, UserRead, UserUpdate

from .errors import raise_integrity_conflict

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.post("/", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    user: UserCreate,
    db: Session = Depends(get_db),
) -> UserRead:
    try:
        return crud.create_user(db, user)
    except IntegrityError as error:
        raise_integrity_conflict(error)


@router.get("/", response_model=list[UserRead])
def list_users(
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    email: Annotated[EmailStr | None, Query()] = None,
    role: Annotated[UserRole | None, Query()] = None,
    db: Session = Depends(get_db),
) -> list[UserRead]:
    return crud.list_users(
        db,
        skip=skip,
        limit=limit,
        email=str(email) if email is not None else None,
        role=role,
    )


@router.get("/{user_id}", response_model=UserRead)
def get_user(
    user_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> UserRead:
    user = crud.get_user(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return user


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    user_id: Annotated[int, Path(gt=0)],
    user: UserUpdate,
    db: Session = Depends(get_db),
) -> UserRead:
    try:
        updated = crud.update_user(db, user_id, user)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return updated
