from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import crud
from app.crud.bill import BillAlreadyPaidError
from app.dependencies import get_db
from app.models import PaymentStatus
from app.schemas import (
    BillingMonth,
    MaintenanceBillCreate,
    MaintenanceBillRead,
    OutstandingDuesRead,
)

from .errors import raise_integrity_conflict

router = APIRouter(tags=["Maintenance Billing"])


@router.post(
    "/api/bills/",
    response_model=MaintenanceBillRead,
    status_code=status.HTTP_201_CREATED,
)
def create_bill(
    bill: MaintenanceBillCreate,
    db: Session = Depends(get_db),
) -> MaintenanceBillRead:
    try:
        created = crud.create_bill(db, bill)
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Flat not found.",
        )
    return created


@router.get("/api/bills/", response_model=list[MaintenanceBillRead])
def list_bills(
    society_id: Annotated[int | None, Query(gt=0)] = None,
    flat_id: Annotated[int | None, Query(gt=0)] = None,
    billing_month: BillingMonth | None = None,
    payment_status: PaymentStatus | None = None,
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[MaintenanceBillRead]:
    return crud.list_bills(
        db,
        skip=skip,
        limit=limit,
        society_id=society_id,
        flat_id=flat_id,
        billing_month=billing_month,
        payment_status=payment_status,
    )


@router.get(
    "/api/bills/{bill_id}",
    response_model=MaintenanceBillRead,
)
def get_bill(
    bill_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> MaintenanceBillRead:
    bill = crud.get_bill(db, bill_id)
    if bill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bill not found.")
    return bill


@router.post(
    "/api/bills/{bill_id}/pay",
    response_model=MaintenanceBillRead,
)
def mark_bill_paid(
    bill_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> MaintenanceBillRead:
    try:
        paid = crud.mark_bill_paid(db, bill_id, date.today())
    except BillAlreadyPaidError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bill has already been paid.",
        ) from error
    except IntegrityError as error:
        raise_integrity_conflict(error)
    if paid is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bill not found.")
    return paid


@router.get(
    "/api/flats/{flat_id}/payment-history",
    response_model=list[MaintenanceBillRead],
)
def list_flat_payment_history(
    flat_id: Annotated[int, Path(gt=0)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=0, le=100)] = 100,
    db: Session = Depends(get_db),
) -> list[MaintenanceBillRead]:
    if crud.get_flat(db, flat_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flat not found.")
    return crud.list_flat_payment_history(db, flat_id, skip=skip, limit=limit)


@router.get(
    "/api/societies/{society_id}/billing/outstanding",
    response_model=OutstandingDuesRead,
)
def get_society_outstanding_dues(
    society_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
) -> OutstandingDuesRead:
    amount = crud.get_society_outstanding_dues(db, society_id)
    if amount is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Society not found.")
    return OutstandingDuesRead(society_id=society_id, outstanding_amount=amount)
