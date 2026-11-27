"""Tutor sign-up (S2-05, CR-01 section 5, contract 10).

What an applicant may learn before approval:
- whether the academy code is valid (accepted trade-off in CR-01, limited by the per-IP rate limit, NFR-14);
- nothing about the academy (rule 6): no response or email here uses the academy's name or id;
- nothing about whether the email already has an account (rule 9): same 202 body, same password hashing work, and
  one email in both cases.
"""
from __future__ import annotations

import threading
from collections import deque
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.email.service import EmailService
from app.email.templates import signup_notice_email
from app.invites.errors import ApiError, validation
from app.invites.security import hash_password, password_problem
from app.invites.service import frontend_url
from app.models import OtpCode, PasswordResetToken, Role, User, UserStatus
from app.models.academy import find_academy_by_join_code
from app.models.base_mixins import utcnow
from app.otp.service import note_decoy_send, send_otp
from app.signup.linkedin import LINKEDIN_MESSAGE, normalise_linkedin_url
from app.signup.schemas import TutorSignup

CODE_MESSAGE = "That academy code is not valid. Please check the code with your academy."
ACCEPTED_MESSAGE = "Your application will be accepted or rejected based on the academy's approval."

MAX_NOTICES_PER_HOUR = 5  # per address, so repeated sign-ups cannot flood the owner's mailbox
_MAX_TRACKED = 5000
_notices: dict[str, deque] = {}
_notice_lock = threading.Lock()


def reset_notice_limits() -> None:
    with _notice_lock:
        _notices.clear()


def _may_send_notice(email: str) -> bool:
    """In memory, per process (same trade-off as the other limits)."""
    now = utcnow()
    hour_ago = now - timedelta(hours=1)
    with _notice_lock:
        if len(_notices) > _MAX_TRACKED:
            for key in [k for k, q in _notices.items() if not q or q[-1] <= hour_ago]:
                del _notices[key]
        sent = _notices.setdefault(email, deque())
        while sent and sent[0] <= hour_ago:
            sent.popleft()
        if len(sent) >= MAX_NOTICES_PER_HOUR:
            return False
        sent.append(now)
        return True


def _checked_fields(data: TutorSignup) -> dict[str, str]:
    """The cleaned values, or 422 with one message per wrong field."""
    fields: dict[str, str] = {}
    full_name = data.full_name.strip()[:200]
    if not full_name:
        fields["full_name"] = "Name is required."
    email = data.email.strip().lower()
    local, _, domain = email.partition("@")
    if not local or not domain or "@" in domain or any(c.isspace() for c in email) or len(email) > 254:
        fields["email"] = "Enter a valid email address."
    fields.update(password_problem(data.password, data.confirm_password))
    linkedin_url = normalise_linkedin_url(data.linkedin_url)
    if linkedin_url is None:
        fields["linkedin_url"] = LINKEDIN_MESSAGE
    if not data.academy_code.strip():
        fields["academy_code"] = "Enter your academy code."
    if fields:
        raise validation(fields)
    return {"full_name": full_name, "email": email, "linkedin_url": linkedin_url}


def _replace_unverified(db: Session, user_id: int, values: dict) -> bool:
    """A newer sign-up takes over an earlier one that never passed the OTP (contract open question 5).

    One transaction: new details, and every old code and reset link dies, so nothing mailed for the earlier sign-up
    can verify or change the new one. False if the row stopped being an unverified pending account meanwhile."""
    now = utcnow()
    claimed = db.execute(update(User).where(
        User.id == user_id, User.status == UserStatus.PENDING, User.email_verified.is_(False),
        User.is_active.is_(True)).values(**values, created_at=now))
    if claimed.rowcount != 1:
        db.rollback()
        return False
    db.execute(update(OtpCode).where(OtpCode.user_id == user_id, OtpCode.consumed_at.is_(None))
               .values(consumed_at=now))
    db.execute(update(PasswordResetToken)
               .where(PasswordResetToken.user_id == user_id, PasswordResetToken.used_at.is_(None))
               .values(used_at=now))
    db.commit()
    return True


def _send_code(db: Session, user: User, mailer: EmailService) -> None:
    """The existing OTP (FR-1.9). No 60 s cooldown for a sign-up, because the previous code was just cancelled; the
    hourly cap still counts, and over it nothing is sent and the answer stays the same."""
    try:
        send_otp(db, user, mailer, cooldown=False)
    except ApiError as e:
        if e.status_code != 429:
            raise


def _tell_owner(email: str, mailer: EmailService) -> None:
    if _may_send_notice(email):
        base = frontend_url()
        mailer.send_safe(signup_notice_email(email, f"{base}/login", f"{base}/forgot-password"))


def sign_up_tutor(db: Session, data: TutorSignup, mailer: EmailService) -> dict:
    """Order of checks as in contract 10.1 (the rate limit sits in the router). Returns the 202 body."""
    values = _checked_fields(data)
    academy = find_academy_by_join_code(db, data.academy_code)
    if academy is None:  # wrong, replaced and suspended look the same; nothing created, no email
        raise ApiError(422, "invalid_academy_code", CODE_MESSAGE, fields={"academy_code": CODE_MESSAGE})

    email = values.pop("email")
    # Hashed before we look the email up, so both paths do the same slow work.
    values.update(academy_id=academy.id, role=Role.TUTOR, password_hash=hash_password(data.password))
    accepted = {"email": email, "otp_required": True, "message": ACCEPTED_MESSAGE}

    note_decoy_send(email)  # for every address, so /otp/verify behaves alike whether or not it was registered
    existing = db.scalar(select(User).where(User.email == email))
    if existing is None:
        user = User(email=email, status=UserStatus.PENDING, is_active=True, email_verified=False, **values)
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if db.scalar(select(User.id).where(User.email == email)) is None:
                raise  # not the unique email: a real fault
            return accepted  # two submissions at once: the other one created the account and sends the code
        _send_code(db, user, mailer)
    elif _replace_unverified(db, existing.id, values):
        db.refresh(existing)
        _send_code(db, existing, mailer)
    else:
        _tell_owner(email, mailer)
    return accepted
