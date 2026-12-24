from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import crud
from app.dependencies import get_db
from app.schemas import BlockCreate, BlockRead, BlockUpdate

from .errors import raise_integrity_conflict

router = APIRouter(prefix="/api/blocks", tags=["Blocks"])


@router.post("/", response_model=BlockRead, status_code=status.HTTP_201_CREATED)
def create_block(
    block: BlockCreate,
    db: Session = Depends(get_db),
) -> BlockRead:
    try:
        created = crud.create_block(db, block)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Society not found.",
        )
    return created


@router.get("/", response_model=list[BlockRead])
def list_blocks(
    society_id: Annotated[int | None, Query(gt=0)] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[BlockRead]:
    if society_id is not None:
        return crud.list_blocks_by_society(db, society_id, skip=skip, limit=limit)
    return crud.list_blocks(db, skip=skip, limit=limit)


@router.get("/{block_id}", response_model=BlockRead)
def get_block(
    block_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> BlockRead:
    block = crud.get_block(db, block_id)
    if block is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block not found.")
    return block


@router.patch("/{block_id}", response_model=BlockRead)
def update_block(
    block_id: Annotated[int, Path(gt=0)],
    block: BlockUpdate,
    db: Session = Depends(get_db),
) -> BlockRead:
    try:
        updated = crud.update_block(db, block_id, block)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block not found.")
    return updated


@router.delete(
    "/{block_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
)
def delete_block(
    block_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> Response:
    try:
        deleted = crud.delete_block(db, block_id)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if deleted is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
