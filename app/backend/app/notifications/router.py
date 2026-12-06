"""/api/admin/notifications (contract 22): delivery status, retry, report-ready. Academy Admin only, own academy only."""
from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.deps import get_db, require_roles
from app.email.service import EmailService, get_email_service
from app.email.templates import report_ready_email
from app.enrollment.schemas import MAX_ID, _iso_date
from app.invites.security import iso
from app.invites.service import frontend_url
from app.models import Notification, Role, User
from app.models.notifications import EVENT_REPORT_MANUAL, NOTIFY_SENT
from app.notifications import delivery
from app.notifications.messages import EVENT_LABELS, build_message
from app.models.base_mixins import utcnow

router = APIRouter(prefix="/admin/notifications", tags=["notifications"])
admin_required = require_roles(Role.ACADEMY_ADMIN)


def _row(n: Notification, person: User, now) -> dict:
    return {"id": n.id, "event_type": n.event_type, "event_label": EVENT_LABELS.get(n.event_type, n.event_type),
            "channel": n.channel, "status": n.status,
            "recipient": {"id": person.id, "full_name": person.full_name, "email": person.email},
            "reference": n.reference, "attempts": n.attempts, "last_error": n.last_error,
            "created_at": iso(n.created_at), "sent_at": iso(n.sent_at) if n.sent_at else None,
            "last_attempt_at": iso(n.last_attempt_at) if n.last_attempt_at else None,
            "can_retry": delivery.can_retry(n, now)}


@router.get("")
def list_notifications(status: Literal["sent", "failed", "pending"] | None = None,
                       event_type: str | None = Query(None, max_length=30),
                       limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0, le=1_000_000),
                       admin: User = Depends(admin_required), db: Session = Depends(get_db)):
    base = select(Notification).where(Notification.academy_id == admin.academy_id)
    counts = dict(db.execute(select(Notification.status, func.count()).where(
        Notification.academy_id == admin.academy_id).group_by(Notification.status)).all())
    query = base
    if status:
        query = query.where(Notification.status == status)
    if event_type:
        query = query.where(Notification.event_type == event_type)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.execute(query.add_columns(User).join(User, User.id == Notification.user_id)
                      .order_by(Notification.id.desc()).limit(limit).offset(offset)).all()
    now = utcnow()
    return {"total": total,
            "counts": {k: counts.get(k, 0) for k in ("sent", "failed", "pending")},
            "event_types": [{"value": v, "label": label} for v, label in EVENT_LABELS.items()],
            "notifications": [_row(n, person, now) for n, person in rows]}


@router.post("/{notification_id}/retry")
def retry_notification(notification_id: int = Path(ge=1, le=MAX_ID), admin: User = Depends(admin_required),
                       db: Session = Depends(get_db), mailer: EmailService = Depends(get_email_service)):
    row = db.get(Notification, notification_id)
    if row is None or row.academy_id != admin.academy_id:
        raise ApiError(404, "not_found", "We could not find that notification.")
    now = utcnow()
    if not delivery.can_retry(row, now):
        raise ApiError(409, "not_retryable", "Only a message that failed can be sent again.")
    outcome = delivery.retry(db, mailer, row, lambda: build_message(db, row))
    if outcome is None:
        raise ApiError(409, "not_retryable", "This message is being sent again already. Reload the list.")
    db.refresh(row)
    if row.last_error == delivery.ERROR_CANNOT_BUILD:
        raise ApiError(409, "cannot_build", "This message can no longer be built: what it was about has changed "
                       "or was removed (for example the invoice is paid).")
    return _row(row, db.get(User, row.user_id), utcnow())


class ReportReadyIn(BaseModel):
    report_type: Literal["attendance", "revenue"]
    start_date: date
    end_date: date

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _date(cls, v):
        return _iso_date(v)

    @field_validator("end_date")
    @classmethod
    def _order(cls, v, info):
        start = info.data.get("start_date")
        if start is not None and v < start:
            raise ValueError("The end date cannot be before the start date.")
        return v


@router.post("/report-ready", status_code=201)
def report_ready(body: ReportReadyIn, admin: User = Depends(admin_required), db: Session = Depends(get_db),
                 mailer: EmailService = Depends(get_email_service)):
    academy = admin.academy
    what = f"{body.report_type} report, {body.start_date.isoformat()} to {body.end_date.isoformat()}"
    link = f"{frontend_url()}/admin/reports/{body.report_type}"
    outcome = delivery.deliver(
        db, mailer, academy_id=academy.id, user_id=admin.id, event_type=EVENT_REPORT_MANUAL, once=False,
        reference=f"report:{body.report_type}:{body.start_date.isoformat()}:{body.end_date.isoformat()}",
        build=lambda: report_ready_email(admin.email, admin.full_name, academy.name, what, link))
    notification_id = db.scalar(select(func.max(Notification.id)).where(
        Notification.user_id == admin.id, Notification.event_type == EVENT_REPORT_MANUAL))
    return {"email_sent": outcome == NOTIFY_SENT, "notification_id": notification_id}
