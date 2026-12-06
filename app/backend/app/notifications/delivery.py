"""Send one notification and record what happened (S2-19, FR-6.5, NFR-6). Owner: Javeria.

The row is written (`pending`) and committed before the email goes out, so a second run, or a run at the same moment,
cannot send the same automatic message again. A `failed` row, or a `pending` row left by a run that stopped in the
middle, is tried again by `retry` (the admin's button, and the send command after RETRY_AFTER_MINUTES, at most
MAX_ATTEMPTS in all). The claim is one conditional UPDATE on the attempt count, so two retries cannot both send.
"""
from collections.abc import Callable
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.email.base import EmailMessage
from app.email.service import EmailService
from app.models.base_mixins import utcnow
from app.models.notifications import NOTIFY_FAILED, NOTIFY_PENDING, NOTIFY_SENT, Notification

MAX_ATTEMPTS = 3  # the first send and two automatic retries
RETRY_AFTER_MINUTES = 15  # automatic retry waits this long after the last attempt
STUCK_PENDING_MINUTES = 30  # a pending row older than this is an interrupted run, the admin may retry it
ERROR_EMAIL = "email_error"
ERROR_CANNOT_BUILD = "cannot_build"


def _aware(moment: datetime | None) -> datetime | None:
    from app.invites.security import as_utc
    return as_utc(moment) if moment is not None else None


def _finish(db: Session, row: Notification, mailer: EmailService, build: Callable[[], EmailMessage]) -> str:
    try:
        sent = mailer.send_safe(build())
    except ValueError:  # a stored address the message class refuses: record it and go on with the others
        sent = False
    row.status = NOTIFY_SENT if sent else NOTIFY_FAILED
    row.sent_at = utcnow() if sent else None
    row.last_error = None if sent else ERROR_EMAIL
    db.commit()
    return row.status


def deliver(db: Session, mailer: EmailService, *, academy_id: int, user_id: int, event_type: str, reference: str,
            build: Callable[[], EmailMessage], once: bool = True) -> str | None:
    """Returns "sent" or "failed", or None when this automatic message was already claimed (`once`). Commits."""
    once_key = reference if once else None
    if once and db.scalar(select(Notification.id).where(
            Notification.user_id == user_id, Notification.event_type == event_type,
            Notification.once_key == once_key).limit(1)) is not None:
        return None
    now = utcnow()
    row = Notification(academy_id=academy_id, user_id=user_id, event_type=event_type, reference=reference,
                       once_key=once_key, attempts=1, last_attempt_at=now)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:  # another run claimed it between the look and the write
        db.rollback()
        return None
    return _finish(db, row, mailer, build)


def is_stuck(row: Notification, now: datetime) -> bool:
    return row.status == NOTIFY_PENDING and (_aware(row.last_attempt_at or row.created_at)
                                             <= now - timedelta(minutes=STUCK_PENDING_MINUTES))


def can_retry(row: Notification, now: datetime) -> bool:
    return row.status == NOTIFY_FAILED or is_stuck(row, now)


def retry(db: Session, mailer: EmailService, row: Notification,
          build: Callable[[], EmailMessage | None]) -> str | None:
    """Try one failed or stuck notification again. Returns the new status, or None when somebody else claimed it
    first. `build` returns None (or raises LookupError) when what the message was about no longer exists; then the
    row stays failed with `last_error = cannot_build` and "failed" is returned. Commits."""
    seen = row.attempts
    now = utcnow()
    claimed = db.execute(update(Notification).where(
        Notification.id == row.id, Notification.attempts == seen,
        Notification.status.in_([NOTIFY_FAILED, NOTIFY_PENDING])).values(
        status=NOTIFY_PENDING, attempts=seen + 1, last_attempt_at=now))
    if claimed.rowcount != 1:
        db.rollback()
        return None
    db.commit()
    db.refresh(row)
    try:
        message = build()
    except LookupError:
        message = None
    if message is None:
        row.status, row.last_error = NOTIFY_FAILED, ERROR_CANNOT_BUILD
        db.commit()
        return NOTIFY_FAILED
    return _finish(db, row, mailer, lambda: message)
