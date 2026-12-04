"""Send one notification and record what happened (S2-19, FR-6.5). Owner: Javeria.

The row is written (`pending`) and committed before the email goes out, so a second run, or a run at the same moment,
cannot send the same automatic message again. No retry (Product Owner, Day 5): a `failed` row stays failed, and a
`pending` row left by a run that stopped in the middle is not sent again either.
"""
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.email.base import EmailMessage
from app.email.service import EmailService
from app.models.base_mixins import utcnow
from app.models.notifications import NOTIFY_FAILED, NOTIFY_SENT, Notification


def deliver(db: Session, mailer: EmailService, *, academy_id: int, user_id: int, event_type: str, reference: str,
            build: Callable[[], EmailMessage], once: bool = True) -> str | None:
    """Returns "sent" or "failed", or None when this automatic message was already claimed (`once`). Commits."""
    once_key = reference if once else None
    if once and db.scalar(select(Notification.id).where(
            Notification.user_id == user_id, Notification.event_type == event_type,
            Notification.once_key == once_key).limit(1)) is not None:
        return None
    row = Notification(academy_id=academy_id, user_id=user_id, event_type=event_type, reference=reference,
                       once_key=once_key)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:  # another run claimed it between the look and the write
        db.rollback()
        return None
    try:
        sent = mailer.send_safe(build())
    except ValueError:  # a stored address the message class refuses: record it and go on with the others
        sent = False
    row.status = NOTIFY_SENT if sent else NOTIFY_FAILED
    row.sent_at = utcnow() if sent else None
    db.commit()
    return row.status
