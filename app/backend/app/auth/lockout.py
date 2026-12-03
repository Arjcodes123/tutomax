"""Login lockout stored in the database (S2-23, NFR-4): 5 failed attempts for one address lock it for 15 minutes.

Before this the counter lived in process memory, so a restart (or a second server process) gave an attacker a fresh
five tries. An unknown address is tracked like a known one, so the answer never says whether an account exists.
Rows older than the window are deleted whenever a new failure is written, so the table cannot grow without limit
from old attempts.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models import LoginFailure
from app.models.base_mixins import utcnow

MAX_FAILED_LOGINS = 5
LOCK_SECONDS = 15 * 60


def _aware(value: datetime) -> datetime:
    """SQLite returns naive datetimes; they were stored as UTC."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def seconds_locked(db: Session, email: str, now: datetime | None = None) -> int:
    """0 when the address may try; otherwise the seconds until its oldest counted failure leaves the window."""
    now = now or utcnow()
    cutoff = now - timedelta(seconds=LOCK_SECONDS)
    times = db.scalars(select(LoginFailure.created_at).where(LoginFailure.email == email,
                                                              LoginFailure.created_at > cutoff)
                       .order_by(LoginFailure.created_at)).all()
    if len(times) < MAX_FAILED_LOGINS:
        return 0
    oldest_that_counts = _aware(times[len(times) - MAX_FAILED_LOGINS])
    return max(1, int((oldest_that_counts + timedelta(seconds=LOCK_SECONDS) - now).total_seconds()) + 1)


def record_failure(db: Session, email: str, now: datetime | None = None) -> None:
    now = now or utcnow()
    db.execute(delete(LoginFailure).where(LoginFailure.created_at <= now - timedelta(seconds=LOCK_SECONDS)))
    db.add(LoginFailure(email=email, created_at=now))
    db.commit()


def clear_failures(db: Session, email: str) -> None:
    db.execute(delete(LoginFailure).where(LoginFailure.email == email))
    db.commit()


def count_rows(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(LoginFailure)) or 0
