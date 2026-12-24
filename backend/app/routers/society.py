from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import crud
from app.dependencies import get_db
from app.schemas import SocietyCreate, SocietyRead, SocietyUpdate

from .errors import raise_integrity_conflict

router = APIRouter(prefix="/api/societies", tags=["Societies"])


@router.post("/", response_model=SocietyRead, status_code=status.HTTP_201_CREATED)
def create_society(
    society: SocietyCreate,
    db: Session = Depends(get_db),
) -> SocietyRead:
    try:
        return crud.create_society(db, society)
    except IntegrityError as error:
        raise_integrity_conflict(error)


@router.get("/", response_model=list[SocietyRead])
def list_societies(
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[SocietyRead]:
    return crud.list_societies(db, skip=skip, limit=limit)


@router.get("/{society_id}", response_model=SocietyRead)
def get_society(
    society_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> SocietyRead:
    society = crud.get_society(db, society_id)
    if society is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Society not found.")
    return society


@router.patch("/{society_id}", response_model=SocietyRead)
def update_society(
    society_id: Annotated[int, Path(gt=0)],
    society: SocietyUpdate,
    db: Session = Depends(get_db),
) -> SocietyRead:
    try:
        updated = crud.update_society(db, society_id, society)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Society not found.")
    return updated


@router.delete(
    "/{society_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
)
def delete_society(
    society_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> Response:
    try:
        deleted = crud.delete_society(db, society_id)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if deleted is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Society not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
