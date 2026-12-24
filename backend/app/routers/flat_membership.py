from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import crud
from app.dependencies import get_db
from app.schemas import (
    FlatMembershipCreate,
    FlatMembershipRead,
    FlatMembershipUpdate,
)

from .errors import raise_integrity_conflict

router = APIRouter(tags=["Flat Memberships"])


@router.post(
    "/api/flat-memberships/",
    response_model=FlatMembershipRead,
    status_code=status.HTTP_201_CREATED,
)
def create_flat_membership(
    membership: FlatMembershipCreate,
    db: Session = Depends(get_db),
) -> FlatMembershipRead:
    try:
        created = crud.create_flat_membership(db, membership)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Referenced flat or user not found.",
        )
    return created


@router.get(
    "/api/flats/{flat_id}/memberships",
    response_model=list[FlatMembershipRead],
)
def list_memberships_by_flat(
    flat_id: Annotated[int, Path(gt=0)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[FlatMembershipRead]:
    if crud.get_flat(db, flat_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flat not found.")
    return crud.list_memberships_by_flat(db, flat_id, skip=skip, limit=limit)


@router.get(
    "/api/users/{user_id}/memberships",
    response_model=list[FlatMembershipRead],
)
def list_memberships_by_user(
    user_id: Annotated[int, Path(gt=0)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[FlatMembershipRead]:
    if crud.get_user(db, user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return crud.list_memberships_by_user(db, user_id, skip=skip, limit=limit)


@router.get(
    "/api/flat-memberships/{membership_id}",
    response_model=FlatMembershipRead,
)
def get_flat_membership(
    membership_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> FlatMembershipRead:
    membership = crud.get_flat_membership(db, membership_id)
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Flat membership not found.",
        )
    return membership


@router.patch(
    "/api/flat-memberships/{membership_id}",
    response_model=FlatMembershipRead,
)
def update_flat_membership(
    membership_id: Annotated[int, Path(gt=0)],
    membership: FlatMembershipUpdate,
    db: Session = Depends(get_db),
) -> FlatMembershipRead:
    try:
        updated = crud.update_flat_membership(db, membership_id, membership)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Flat membership not found.",
        )
    return updated


@router.delete(
    "/api/flat-memberships/{membership_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
)
def delete_flat_membership(
    membership_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> Response:
    deleted = crud.delete_flat_membership(db, membership_id)
    if deleted is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Flat membership not found.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
