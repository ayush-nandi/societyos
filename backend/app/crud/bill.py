from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Block, Flat, MaintenanceBill, PaymentStatus, Society
from app.schemas import MaintenanceBillCreate

from .base import commit_and_refresh, validate_pagination


class BillAlreadyPaidError(Exception):
    pass


def create_bill(db: Session, bill: MaintenanceBillCreate) -> MaintenanceBill | None:
    if db.get(Flat, bill.flat_id) is None:
        return None
    db_bill = MaintenanceBill(
        flat_id=bill.flat_id,
        billing_month=bill.billing_month,
        amount=bill.amount,
        payment_status=bill.payment_status,
    )
    db.add(db_bill)
    return commit_and_refresh(db, db_bill)


def get_bill(db: Session, bill_id: int) -> MaintenanceBill | None:
    return db.get(MaintenanceBill, bill_id)


def list_bills(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    *,
    society_id: int | None = None,
    flat_id: int | None = None,
    billing_month: date | None = None,
    payment_status: PaymentStatus | None = None,
) -> list[MaintenanceBill]:
    validate_pagination(skip, limit)
    statement = select(MaintenanceBill)
    if society_id is not None:
        statement = (
            statement.join(Flat, MaintenanceBill.flat_id == Flat.id)
            .join(Block, Flat.block_id == Block.id)
            .where(Block.society_id == society_id)
        )
    if flat_id is not None:
        statement = statement.where(MaintenanceBill.flat_id == flat_id)
    if billing_month is not None:
        statement = statement.where(MaintenanceBill.billing_month == billing_month)
    if payment_status is not None:
        statement = statement.where(MaintenanceBill.payment_status == payment_status)
    statement = (
        statement.order_by(
            MaintenanceBill.billing_month.desc(),
            MaintenanceBill.id,
        )
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def mark_bill_paid(
    db: Session,
    bill_id: int,
    payment_date: date,
) -> MaintenanceBill | None:
    db_bill = db.scalar(
        select(MaintenanceBill)
        .where(MaintenanceBill.id == bill_id)
        .with_for_update()
    )
    if db_bill is None:
        return None
    if db_bill.payment_status is PaymentStatus.PAID:
        raise BillAlreadyPaidError
    db_bill.payment_status = PaymentStatus.PAID
    db_bill.payment_date = payment_date
    return commit_and_refresh(db, db_bill)


def list_flat_payment_history(
    db: Session,
    flat_id: int,
    skip: int = 0,
    limit: int = 100,
) -> list[MaintenanceBill]:
    validate_pagination(skip, limit)
    statement = (
        select(MaintenanceBill)
        .where(
            MaintenanceBill.flat_id == flat_id,
            MaintenanceBill.payment_status == PaymentStatus.PAID,
        )
        .order_by(
            MaintenanceBill.payment_date.desc(),
            MaintenanceBill.id,
        )
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def get_society_outstanding_dues(
    db: Session,
    society_id: int,
) -> Decimal | None:
    if db.get(Society, society_id) is None:
        return None
    statement = (
        select(func.coalesce(func.sum(MaintenanceBill.amount), 0))
        .join(Flat, MaintenanceBill.flat_id == Flat.id)
        .join(Block, Flat.block_id == Block.id)
        .where(
            Block.society_id == society_id,
            MaintenanceBill.payment_status == PaymentStatus.UNPAID,
        )
    )
    return db.scalar(statement)
