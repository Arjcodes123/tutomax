"""/api/me/notifications (contract 23): the signed-in person's own alerts for screens 52 and 53. Owner: Javeria.

Same rows as the emails of contract 18 and 22 (status `sent` only); nothing is created here, only read and marked read.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.billing.calc import money
from app.core.errors import ApiError
from app.deps import get_db, require_roles
from app.enrollment.schemas import MAX_ID
from app.invites.security import iso
from app.models import Attendance, Class, ClassSession, Invoice, Notification, Payment, Role, User
from app.models.base_mixins import utcnow
from app.models.notifications import (EVENT_ABSENCE, EVENT_FEE_DUE_SOON, EVENT_FEE_MANUAL, EVENT_FEE_OVERDUE,
                                      EVENT_PAYMENT_RECEIPT, EVENT_REPORT_MANUAL, EVENT_REPORT_READY, NOTIFY_SENT)
from app.notifications.messages import EVENT_LABELS

router = APIRouter(prefix="/me/notifications", tags=["alerts"])
signed_in = require_roles(Role.STUDENT, Role.PARENT, Role.TUTOR, Role.ACADEMY_ADMIN, Role.PLATFORM_ADMIN)

LINKS = {EVENT_ABSENCE: "/home", EVENT_FEE_DUE_SOON: "/home/fees", EVENT_FEE_OVERDUE: "/home/fees",
         EVENT_FEE_MANUAL: "/home/fees", EVENT_PAYMENT_RECEIPT: "/home/fees", EVENT_REPORT_READY: "/admin/reports",
         EVENT_REPORT_MANUAL: "/admin/reports"}


def _who(db: Session, viewer: User, student_id: int) -> str:
    """'' when the message is about the viewer, else ' for <name>' (a parent's message names the child)."""
    if student_id == viewer.id:
        return ""
    student = db.get(User, student_id)
    return f" for {student.full_name}" if student else ""


def message_for(db: Session, row: Notification, viewer: User) -> str:
    """One plain sentence from the stored reference; the label when what it was about is gone. No address inside."""
    label = EVENT_LABELS.get(row.event_type, row.event_type)
    parts = row.reference.split(":")
    try:
        if row.event_type == EVENT_ABSENCE and len(parts) == 4 and parts[0] == "session":
            found = db.execute(select(ClassSession, Class.name).join(Class, Class.id == ClassSession.class_id)
                               .where(ClassSession.id == int(parts[1]), Class.academy_id == row.academy_id)).first()
            student = db.get(User, int(parts[3]))
            if found and student:
                who = "You were" if student.id == viewer.id else f"{student.full_name} was"
                return f"{who} marked absent in {found[1]} on {found[0].session_date.isoformat()}."
        elif row.event_type in (EVENT_FEE_DUE_SOON, EVENT_FEE_OVERDUE, EVENT_FEE_MANUAL) and len(parts) == 2:
            inv = db.get(Invoice, int(parts[1]))
            if inv and inv.academy_id == row.academy_id:
                state = "was due on" if row.event_type == EVENT_FEE_OVERDUE else "is due on"
                return (f"Invoice INV-{inv.id:05d}{_who(db, viewer, inv.student_user_id)} ({inv.currency} "
                        f"{money(inv.total)}) {state} {inv.due_date.isoformat()}.")
        elif row.event_type == EVENT_PAYMENT_RECEIPT and len(parts) == 2:
            pay = db.get(Payment, int(parts[1]))
            inv = db.get(Invoice, pay.invoice_id) if pay else None
            if pay and inv and inv.academy_id == row.academy_id:
                return f"Payment received for invoice INV-{inv.id:05d} ({pay.currency} {money(pay.amount)})."
        elif row.event_type == EVENT_REPORT_READY and len(parts) == 2:
            return f"Your reports for {parts[1]} are ready."
        elif row.event_type == EVENT_REPORT_MANUAL and len(parts) == 4:
            return f"Your {parts[1]} report, {parts[2]} to {parts[3]}, is ready."
    except ValueError:  # a reference that is not shaped as expected: show the label only
        pass
    return label


def _row(db: Session, n: Notification, viewer: User) -> dict:
    return {"id": n.id, "event_type": n.event_type, "label": EVENT_LABELS.get(n.event_type, n.event_type),
            "message": message_for(db, n, viewer), "link": LINKS.get(n.event_type), "status": n.status,
            "created_at": iso(n.created_at), "sent_at": iso(n.sent_at) if n.sent_at else None,
            "read": n.read_at is not None, "read_at": iso(n.read_at) if n.read_at else None}


def _own(user: User):
    return (Notification.user_id == user.id, Notification.academy_id == user.academy_id,
            Notification.status == NOTIFY_SENT)


def _unread(db: Session, user: User) -> int:
    return db.scalar(select(func.count()).select_from(Notification).where(
        *_own(user), Notification.read_at.is_(None))) or 0


@router.get("")
def list_alerts(unread_only: bool = False, limit: int = Query(20, ge=1, le=100),
                offset: int = Query(0, ge=0, le=1_000_000), user: User = Depends(signed_in),
                db: Session = Depends(get_db)):
    query = select(Notification).where(*_own(user))
    if unread_only:
        query = query.where(Notification.read_at.is_(None))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(Notification.id.desc()).limit(limit).offset(offset)).all()
    return {"total": total, "unread": _unread(db, user), "notifications": [_row(db, n, user) for n in rows]}


@router.get("/unread-count")
def unread_count(user: User = Depends(signed_in), db: Session = Depends(get_db)):
    return {"unread": _unread(db, user)}


@router.post("/read-all")
def read_all(user: User = Depends(signed_in), db: Session = Depends(get_db)):
    result = db.execute(update(Notification).where(*_own(user), Notification.read_at.is_(None))
                        .values(read_at=utcnow()))
    db.commit()
    return {"marked": result.rowcount}


@router.post("/{notification_id}/read")
def mark_read(notification_id: int = Path(ge=1, le=MAX_ID), user: User = Depends(signed_in),
              db: Session = Depends(get_db)):
    row = db.get(Notification, notification_id)
    if row is None or row.user_id != user.id or row.status != NOTIFY_SENT:
        raise ApiError(404, "not_found", "We could not find that alert.")
    if row.read_at is None:
        row.read_at = utcnow()
        db.commit()
    return _row(db, row, user)
