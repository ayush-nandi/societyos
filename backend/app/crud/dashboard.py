from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.models import (
    Block,
    CommunityEvent,
    Complaint,
    ComplaintStatus,
    Flat,
    FlatMembership,
    FlatStatus,
    MaintenanceBill,
    MaintenanceTask,
    MembershipType,
    PaymentStatus,
    Society,
    TaskStatus,
)
from app.schemas import SocietyDashboardRead


def get_society_dashboard(
    db: Session,
    society_id: int,
) -> SocietyDashboardRead | None:
    if db.get(Society, society_id) is None:
        return None

    total_blocks = db.scalar(
        select(func.count(Block.id)).where(Block.society_id == society_id)
    ) or 0
    flat_counts = {flat_status: 0 for flat_status in FlatStatus}
    flat_rows = db.execute(
        select(Flat.status, func.count(Flat.id))
        .join(Block, Flat.block_id == Block.id)
        .where(Block.society_id == society_id)
        .group_by(Flat.status)
    )
    for flat_status, count in flat_rows:
        flat_counts[flat_status] = count
    total_flats = sum(flat_counts.values())

    membership_counts = {
        MembershipType.OWNER: 0,
        MembershipType.RESIDENT: 0,
    }
    membership_rows = db.execute(
        select(
            FlatMembership.membership_type,
            func.count(distinct(FlatMembership.user_id)),
        )
        .join(Flat, FlatMembership.flat_id == Flat.id)
        .join(Block, Flat.block_id == Block.id)
        .where(Block.society_id == society_id)
        .group_by(FlatMembership.membership_type)
    )
    for membership_type, count in membership_rows:
        membership_counts[membership_type] = count

    bill_counts = {PaymentStatus.PAID: 0, PaymentStatus.UNPAID: 0}
    outstanding_dues = Decimal("0.00")
    bill_rows = db.execute(
        select(
            MaintenanceBill.payment_status,
            func.count(MaintenanceBill.id),
            func.sum(MaintenanceBill.amount),
        )
        .join(Flat, MaintenanceBill.flat_id == Flat.id)
        .join(Block, Flat.block_id == Block.id)
        .where(Block.society_id == society_id)
        .group_by(MaintenanceBill.payment_status)
    )
    for payment_status, count, amount in bill_rows:
        bill_counts[payment_status] = count
        if payment_status is PaymentStatus.UNPAID and amount is not None:
            outstanding_dues = amount

    complaint_counts = {complaint_status: 0 for complaint_status in ComplaintStatus}
    complaint_rows = db.execute(
        select(Complaint.status, func.count(Complaint.id))
        .where(Complaint.society_id == society_id)
        .group_by(Complaint.status)
    )
    for complaint_status, count in complaint_rows:
        complaint_counts[complaint_status] = count

    task_counts = {TaskStatus.PENDING: 0, TaskStatus.COMPLETED: 0}
    task_rows = db.execute(
        select(MaintenanceTask.status, func.count(MaintenanceTask.id))
        .where(
            MaintenanceTask.society_id == society_id,
            MaintenanceTask.status.in_(
                (TaskStatus.PENDING, TaskStatus.COMPLETED)
            ),
        )
        .group_by(MaintenanceTask.status)
    )
    for task_status, count in task_rows:
        task_counts[task_status] = count

    upcoming_events = list(
        db.scalars(
            select(CommunityEvent)
            .where(
                CommunityEvent.society_id == society_id,
                CommunityEvent.start_time >= datetime.now(timezone.utc),
            )
            .order_by(CommunityEvent.start_time, CommunityEvent.id)
            .limit(5)
        ).all()
    )

    return SocietyDashboardRead(
        society_id=society_id,
        total_blocks=total_blocks,
        total_flats=total_flats,
        flat_counts_by_status=flat_counts,
        distinct_resident_count=membership_counts[MembershipType.RESIDENT],
        distinct_owner_count=membership_counts[MembershipType.OWNER],
        paid_bill_count=bill_counts[PaymentStatus.PAID],
        unpaid_bill_count=bill_counts[PaymentStatus.UNPAID],
        outstanding_dues=outstanding_dues,
        complaint_counts_by_status=complaint_counts,
        pending_task_count=task_counts[TaskStatus.PENDING],
        completed_task_count=task_counts[TaskStatus.COMPLETED],
        upcoming_events=upcoming_events,
    )
