from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Block,
    Flat,
    FlatMembership,
    MaintenanceTask,
    Society,
    TaskPriority,
    TaskStatus,
    User,
)
from app.schemas import MaintenanceTaskCreate, MaintenanceTaskUpdate

from .base import commit_and_refresh, validate_pagination


def _user_belongs_to_society(
    db: Session,
    user_id: int,
    society_id: int,
) -> bool:
    membership_id = db.scalar(
        select(FlatMembership.id)
        .join(Flat, FlatMembership.flat_id == Flat.id)
        .join(Block, Flat.block_id == Block.id)
        .where(
            FlatMembership.user_id == user_id,
            Block.society_id == society_id,
        )
        .limit(1)
    )
    return membership_id is not None


def create_maintenance_task(
    db: Session,
    task: MaintenanceTaskCreate,
) -> MaintenanceTask | None:
    if db.get(Society, task.society_id) is None:
        return None
    if task.assigned_to_user_id is not None and not _user_belongs_to_society(
        db,
        task.assigned_to_user_id,
        task.society_id,
    ):
        return None
    task_data = task.model_dump()
    task_data["completed_date"] = (
        date.today() if task.status is TaskStatus.COMPLETED else None
    )
    db_task = MaintenanceTask(**task_data)
    db.add(db_task)
    return commit_and_refresh(db, db_task)


def get_maintenance_task(
    db: Session,
    task_id: int,
) -> MaintenanceTask | None:
    return db.get(MaintenanceTask, task_id)


def list_maintenance_tasks(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    *,
    society_id: int | None = None,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assigned_to_user_id: int | None = None,
) -> list[MaintenanceTask]:
    validate_pagination(skip, limit)
    statement = select(MaintenanceTask)
    if society_id is not None:
        statement = statement.where(MaintenanceTask.society_id == society_id)
    if status is not None:
        statement = statement.where(MaintenanceTask.status == status)
    if priority is not None:
        statement = statement.where(MaintenanceTask.priority == priority)
    if assigned_to_user_id is not None:
        statement = statement.where(
            MaintenanceTask.assigned_to_user_id == assigned_to_user_id
        )
    statement = statement.order_by(MaintenanceTask.id).offset(skip).limit(limit)
    return list(db.scalars(statement).all())


def update_maintenance_task(
    db: Session,
    task_id: int,
    task: MaintenanceTaskUpdate,
) -> MaintenanceTask | None:
    db_task = get_maintenance_task(db, task_id)
    if db_task is None:
        return None

    task_data = task.model_dump(exclude_unset=True)
    assigned_to_user_id = task_data.get("assigned_to_user_id")
    if assigned_to_user_id is not None and not _user_belongs_to_society(
        db,
        assigned_to_user_id,
        db_task.society_id,
    ):
        return None
    for field, value in task_data.items():
        setattr(db_task, field, value)
    if db_task.status is TaskStatus.COMPLETED:
        if db_task.completed_date is None:
            db_task.completed_date = date.today()
    else:
        db_task.completed_date = None
    return commit_and_refresh(db, db_task)
