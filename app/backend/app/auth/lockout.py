"""Login lockout stored in the database (S2-23, NFR-4): 5 failed attempts for one address lock it for 15 minutes.

Before this the counter lived in process memory, so a restart (or a second server process) gave an attacker a fresh
five tries. An unknown address is tracked like a known one, so the answer never says whether an account exists.
Rows older than the window are deleted whenever a new failure is written, so the table cannot grow without limit
from old attempts.

Day 8: the attempt is taken BEFORE the password is checked (`reserve_attempt`, one statement), so a burst of simultaneous
guesses cannot all be checked: exactly five get through, the rest are refused with 429 unchecked.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, insert, literal, select, text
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


def reserve_attempt(db: Session, email: str, now: datetime | None = None) -> int:
    """Take one of the five attempts BEFORE the password is checked. Returns 0 when the attempt was reserved, or the
    seconds to wait when the address is locked (nothing is written then).

    Counting and writing are ONE statement (INSERT ... SELECT ... WHERE count < 5), so thirty guesses sent at the
    same instant reserve exactly five slots and the other twenty-five are refused without their password being
    checked (Day 7 defect: counting first and recording after let 19 of 30 through). SQLite runs a write statement
    alone. PostgreSQL needs the one row lock taken first, here a transaction-scoped advisory lock on the address
    (released at commit), because two READ COMMITTED statements could otherwise both see four rows.
    A good login deletes the address's rows (`clear_failures`), so a reserved slot only stays when the guess was wrong.
    """
    now = now or utcnow()
    cutoff = now - timedelta(seconds=LOCK_SECONDS)
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(hashtext(:e))"), {"e": email})
    db.execute(delete(LoginFailure).where(LoginFailure.created_at <= cutoff))
    in_window = (select(func.count()).select_from(LoginFailure)
                 .where(LoginFailure.email == email, LoginFailure.created_at > cutoff).scalar_subquery())
    stmt = insert(LoginFailure).from_select(
        ["email", "created_at"], select(literal(email), literal(now)).where(in_window < MAX_FAILED_LOGINS))
    reserved = db.execute(stmt).rowcount == 1
    db.commit()
    return 0 if reserved else max(1, seconds_locked(db, email, now))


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
