from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import crud
from app.dependencies import get_db
from app.schemas import FlatCreate, FlatRead, FlatUpdate

from .errors import raise_integrity_conflict

router = APIRouter(prefix="/api/flats", tags=["Flats"])


@router.post("/", response_model=FlatRead, status_code=status.HTTP_201_CREATED)
def create_flat(
    flat: FlatCreate,
    db: Session = Depends(get_db),
) -> FlatRead:
    try:
        created = crud.create_flat(db, flat)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Block not found.",
        )
    return created


@router.get("/", response_model=list[FlatRead])
def list_flats(
    block_id: Annotated[int | None, Query(gt=0)] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[FlatRead]:
    if block_id is not None:
        return crud.list_flats_by_block(db, block_id, skip=skip, limit=limit)
    return crud.list_flats(db, skip=skip, limit=limit)


@router.get("/{flat_id}", response_model=FlatRead)
def get_flat(
    flat_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> FlatRead:
    flat = crud.get_flat(db, flat_id)
    if flat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flat not found.")
    return flat


@router.patch("/{flat_id}", response_model=FlatRead)
def update_flat(
    flat_id: Annotated[int, Path(gt=0)],
    flat: FlatUpdate,
    db: Session = Depends(get_db),
) -> FlatRead:
    try:
        updated = crud.update_flat(db, flat_id, flat)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flat not found.")
    return updated


@router.delete(
    "/{flat_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
)
def delete_flat(
    flat_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> Response:
    try:
        deleted = crud.delete_flat(db, flat_id)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if deleted is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flat not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
