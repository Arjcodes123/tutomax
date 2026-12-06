"""Sliding-window counters in the database (S2-23): the per-IP limits and the sign-up notice limit survive a restart and
are shared by every server process. Owner: Javeria.

`hit()` counts one request and says how long to wait when the limit is used up. The count and the new row are written
in one transaction; two requests at the very same moment can both pass when the count is one below the limit (a
overshoot of at most the number of parallel requests, the same trade-off as the login lockout of S2-23)."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.invites.security import as_utc
from app.models import RateHit
from app.models.base_mixins import utcnow

_ignore_before = None  # tests only: reset_ip_limits() sets it, hits before it are forgotten
_last_sweep = None
SWEEP_EVERY = timedelta(minutes=10)
KEEP = timedelta(hours=2)  # longer than the longest window (1 hour)


def forget_everything_before_now() -> None:
    global _ignore_before
    _ignore_before = utcnow()


def hit(db: Session, bucket: str, subject: str, max_requests: int, window_seconds: int) -> int | None:
    """None if this request is allowed (and counted); else the seconds until it would be."""
    global _last_sweep
    now = utcnow()
    subject = subject[:254]
    start = now - timedelta(seconds=window_seconds)
    if _ignore_before is not None and _ignore_before > start:
        start = _ignore_before
    if _last_sweep is None or now - _last_sweep > SWEEP_EVERY:
        db.execute(delete(RateHit).where(RateHit.created_at < now - KEEP))
        _last_sweep = now
    where = (RateHit.bucket == bucket, RateHit.subject == subject, RateHit.created_at > start)
    count, oldest = db.execute(select(func.count(), func.min(RateHit.created_at)).where(*where)).one()
    if count >= max_requests:
        db.commit()
        wait = int(window_seconds - (now - as_utc(oldest)).total_seconds()) + 1
        return max(wait, 1)
    db.add(RateHit(bucket=bucket, subject=subject, created_at=now))
    db.commit()
    return None
