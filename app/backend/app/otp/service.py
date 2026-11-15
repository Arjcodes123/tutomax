"""OTP generate / send / verify / resend (FR-1.1, screen 05 step 2).

Rules (confirmed here, contract section 4 updated):
- 6 digits, valid 10 minutes, stored as HMAC only.
- 5 wrong guesses lock that code (429 rate_limited); the user must request a new one.
- Resend: at least 60 s between sends, at most 5 codes per rolling hour. A new code cancels older ones.
- No account enumeration (S1-16): verify answers identically for unknown, verified, deactivated and "no live code"
  accounts (422, attempts_left 4, and 429 after 5 misses via an in-memory counter). Resend always answers 202 with
  the same body, even inside the cooldown or over the hourly cap (nothing is sent then).
"""
from __future__ import annotations

import hmac
import secrets
import threading
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.email.service import EmailService
from app.email.templates import otp_email
from app.invites.errors import ApiError
from app.invites.security import as_utc, hash_otp
from app.models import OtpCode, User
from app.models.base_mixins import utcnow

OTP_MINUTES = 10
MAX_ATTEMPTS = 5
RESEND_COOLDOWN_SECONDS = 60
MAX_SENDS_PER_HOUR = 5


def _rate_limited(seconds: int, message: str) -> ApiError:
    wait = max(int(seconds), 0)
    return ApiError(429, "rate_limited", message, headers={"Retry-After": str(wait)}, retry_after_seconds=wait)


_FAKE_MISS_WINDOW = timedelta(minutes=OTP_MINUTES)
_MAX_TRACKED = 5000
_fake_misses: dict[str, tuple[int, object]] = {}  # email -> (misses, first miss time); in memory, a restart clears it
_fake_lock = threading.Lock()


def _fake_attempt(email: str) -> int:
    """Count a verify miss for an address with no usable code, so it locks after MAX_ATTEMPTS like a real one.
    Returns the misses so far (including this one)."""
    now = utcnow()
    key = email.strip().lower()
    with _fake_lock:
        if len(_fake_misses) > _MAX_TRACKED:
            for k in [k for k, (_, t) in _fake_misses.items() if now - t > _FAKE_MISS_WINDOW]:
                del _fake_misses[k]
        count, first = _fake_misses.get(key, (0, now))
        if now - first > _FAKE_MISS_WINDOW:
            count, first = 0, now
        _fake_misses[key] = (count + 1, first)
        return count + 1


def reset_fake_attempts() -> None:
    with _fake_lock:
        _fake_misses.clear()


def _locked() -> ApiError:
    return _rate_limited(RESEND_COOLDOWN_SECONDS, "Too many wrong attempts. Request a new code.")


def _fake_miss(email: str) -> ApiError:
    """The answer for 'nothing to verify against'. Must look exactly like a real wrong guess on a live code."""
    n = _fake_attempt(email)
    if n > MAX_ATTEMPTS:
        return _locked()
    return ApiError(422, "otp_invalid", "That code is not correct.", attempts_left=MAX_ATTEMPTS - n)


def find_user(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.strip().lower()))


def _latest(db: Session, user: User) -> OtpCode | None:
    return db.scalar(select(OtpCode).where(OtpCode.user_id == user.id).order_by(OtpCode.id.desc()))


def send_otp(db: Session, user: User, mailer: EmailService) -> int:
    """Create a fresh code, cancel older ones, email it. Returns the cooldown in seconds.

    Raises 429 if the user asked too soon or too often (the accept-invite flow sends the first one, so it never trips).
    """
    now = utcnow()
    last = _latest(db, user)
    if last is not None:
        wait = RESEND_COOLDOWN_SECONDS - (now - as_utc(last.created_at)).total_seconds()
        if wait > 0:
            raise _rate_limited(wait + 0.999, "Please wait before requesting another code.")
    hour_ago = now - timedelta(hours=1)
    sent = db.scalar(select(func.count()).select_from(OtpCode)
                     .where(OtpCode.user_id == user.id, OtpCode.created_at > hour_ago))
    if sent >= MAX_SENDS_PER_HOUR:
        oldest = db.scalars(select(OtpCode).where(OtpCode.user_id == user.id, OtpCode.created_at > hour_ago)
                            .order_by(OtpCode.id)).first()
        retry = 3600 - (now - as_utc(oldest.created_at)).total_seconds()
        raise _rate_limited(retry + 0.999, "Too many codes requested. Try again later.")
    for old in db.scalars(select(OtpCode).where(OtpCode.user_id == user.id, OtpCode.consumed_at.is_(None))):
        old.consumed_at = now
    code = f"{secrets.randbelow(10 ** 6):06d}"
    db.add(OtpCode(user_id=user.id, code_hash=hash_otp(user.id, code), expires_at=now + timedelta(minutes=OTP_MINUTES),
                   attempts=0))
    db.commit()
    mailer.send_safe(otp_email(user.email, code, OTP_MINUTES))
    return RESEND_COOLDOWN_SECONDS


def resend_otp(db: Session, email: str, mailer: EmailService) -> int:
    """Always the same 202 body: unknown, verified, deactivated, inside the cooldown or over the hourly cap all look
    alike (no account enumeration). In the last two cases nothing is sent. The UI countdown is client side."""
    user = find_user(db, email)
    if user is None or user.email_verified or not user.is_active:
        return RESEND_COOLDOWN_SECONDS
    try:
        send_otp(db, user, mailer)
    except ApiError as e:
        if e.status_code != 429:
            raise
    return RESEND_COOLDOWN_SECONDS


def verify_otp(db: Session, email: str, code: str) -> User:
    user = find_user(db, email)
    if user is None or user.email_verified or not user.is_active:
        raise _fake_miss(email)
    now = utcnow()
    otp = db.scalar(select(OtpCode).where(OtpCode.user_id == user.id, OtpCode.consumed_at.is_(None))
                    .order_by(OtpCode.id.desc()))
    if otp is None or as_utc(otp.expires_at) <= now:
        # Same answer as an unknown email (a 410 here would say "this account exists"). The UI offers Resend.
        raise _fake_miss(email)
    if otp.attempts >= MAX_ATTEMPTS:
        raise _locked()
    if not hmac.compare_digest(otp.code_hash, hash_otp(user.id, code.strip())):
        # Atomic increment (no read-modify-write), so parallel wrong guesses cannot slip past the limit.
        db.execute(update(OtpCode).where(OtpCode.id == otp.id).values(attempts=OtpCode.attempts + 1))
        db.commit()
        db.refresh(otp)
        raise ApiError(422, "otp_invalid", "That code is not correct.", attempts_left=max(MAX_ATTEMPTS - otp.attempts, 0))
    otp.consumed_at = now
    user.email_verified = True
    db.commit()
    return user
