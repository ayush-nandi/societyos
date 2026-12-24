from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import crud
from app.dependencies import get_db
from app.models import TaskPriority, TaskStatus
from app.schemas import (
    MaintenanceTaskCreate,
    MaintenanceTaskRead,
    MaintenanceTaskUpdate,
)

from .errors import raise_integrity_conflict

router = APIRouter(prefix="/api/tasks", tags=["Maintenance Tasks"])


@router.post("/", response_model=MaintenanceTaskRead, status_code=status.HTTP_201_CREATED)
def create_maintenance_task(
    task: MaintenanceTaskCreate,
    db: Session = Depends(get_db),
) -> MaintenanceTaskRead:
    try:
        created = crud.create_maintenance_task(db, task)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Society or assigned member not found.",
        )
    return created


@router.get("/", response_model=list[MaintenanceTaskRead])
def list_maintenance_tasks(
    society_id: Annotated[int | None, Query(gt=0)] = None,
    task_status: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = None,
    assigned_to_user_id: Annotated[int | None, Query(gt=0)] = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[MaintenanceTaskRead]:
    return crud.list_maintenance_tasks(
        db,
        skip=skip,
        limit=limit,
        society_id=society_id,
        status=task_status,
        priority=priority,
        assigned_to_user_id=assigned_to_user_id,
    )


@router.get("/{task_id}", response_model=MaintenanceTaskRead)
def get_maintenance_task(
    task_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> MaintenanceTaskRead:
    task = crud.get_maintenance_task(db, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Maintenance task not found.",
        )
    return task


@router.patch("/{task_id}", response_model=MaintenanceTaskRead)
def update_maintenance_task(
    task_id: Annotated[int, Path(gt=0)],
    task: MaintenanceTaskUpdate,
    db: Session = Depends(get_db),
) -> MaintenanceTaskRead:
    try:
        updated = crud.update_maintenance_task(db, task_id, task)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task or assigned member not found in the task's society.",
        )
    return updated
