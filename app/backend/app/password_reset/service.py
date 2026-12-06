"""Forgot / reset password (S1-07, screens 03 and 04).

Rules:
- The reset link is valid 24 hours and works exactly once. Only the sha256 of the token is stored.
- Asking for a link never reveals whether the email exists (always the same 202, sent before the account is looked up). Per user we silently stop
  after MAX_LINKS_PER_HOUR, so nobody can flood a mailbox, and we cannot return a 429 without leaking existence.
- A new request cancels older unused links of that user once its email has gone out. If the email fails, the new
  link is removed (it does not count towards the hourly limit) and older links keep working (S2-20).
- A successful reset cancels all of them.
- The password rule and the argon2 hash come from app.core.security (Abdul Rehman Javaid).
"""
from __future__ import annotations

import logging
from datetime import timedelta

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.security import hash_password, password_problem
from app.email.service import EmailService
from app.email.templates import password_reset_email, signup_unfinished_email
from app.invites.errors import invalid_link, validation
from app.invites.security import as_utc, hash_token, new_token
from app.invites.service import frontend_url
from app.models import PasswordResetToken, User, UserStatus
from app.models.base_mixins import utcnow
from app.signup.service import _may_send_notice  # the same per-address hourly cap as the sign-up notice

log = logging.getLogger("tutomax.password_reset")

RESET_HOURS = 24
MAX_LINKS_PER_HOUR = 3


def _unfinished_signup(user: User) -> bool:
    """A tutor who signed up with an academy code and never entered the emailed code (CR-01, PO decision 6)."""
    return user.status == UserStatus.PENDING and not user.email_verified


def request_reset(db: Session, email: str, mailer: EmailService) -> None:
    """Send a reset link if the account exists and is active. Returns nothing either way."""
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None or not user.is_active:
        return
    if _unfinished_signup(user):  # PO decision 6: no link, and a reset never counts as the email check
        if _may_send_notice(db, user.email):
            mailer.send_safe(signup_unfinished_email(user.email, f"{frontend_url()}/signup"))
        return
    now = utcnow()
    recent = db.scalar(select(func.count()).select_from(PasswordResetToken)
                       .where(PasswordResetToken.user_id == user.id,
                              PasswordResetToken.created_at > now - timedelta(hours=1)))
    if recent >= MAX_LINKS_PER_HOUR:
        return
    token = new_token()
    row = PasswordResetToken(user_id=user.id, token_hash=hash_token(token),
                             expires_at=now + timedelta(hours=RESET_HOURS))
    db.add(row)
    db.commit()
    row_id = row.id
    link = f"{frontend_url()}/reset-password?token={token}"
    if not mailer.send_safe(password_reset_email(user.email, link, RESET_HOURS)):
        db.execute(delete(PasswordResetToken).where(PasswordResetToken.id == row_id))
    else:  # only older rows: of two requests at the same moment the newer link survives
        db.execute(update(PasswordResetToken)
                   .where(PasswordResetToken.user_id == user.id, PasswordResetToken.id < row_id,
                          PasswordResetToken.used_at.is_(None))
                   .values(used_at=now))
    db.commit()


def request_reset_later(bind, email: str, mailer: EmailService) -> None:
    """`request_reset` for the background task: its own session (the request's one is closed by then). A failure here
    cannot reach the browser, which already has its answer, so it is only logged (no address, no link)."""
    try:
        with Session(bind=bind, autoflush=False, expire_on_commit=False) as db:
            request_reset(db, email, mailer)
    except Exception as exc:  # noqa: BLE001
        log.error("password reset request failed: %s", type(exc).__name__)


def find_open_token(db: Session, token: str) -> PasswordResetToken:
    row = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(token)))
    if row is None or row.used_at is not None or as_utc(row.expires_at) <= utcnow():
        raise invalid_link()
    return row


def reset_password(db: Session, token: str, password: str, confirm: str) -> User:
    row = find_open_token(db, token)
    fields: dict[str, str] = {}
    problem = password_problem(password)
    if problem:
        fields["password"] = problem
    if password != confirm:
        fields["confirm_password"] = "Passwords do not match."
    if fields:  # a typo must not burn the link
        raise validation(fields)
    user = db.get(User, row.user_id)
    if user is None or not user.is_active or _unfinished_signup(user):  # also a link issued before decision 6
        raise invalid_link()
    now = utcnow()
    # Atomic claim: if two requests race with the same token, only one UPDATE matches used_at IS NULL.
    claimed = db.execute(update(PasswordResetToken)
                         .where(PasswordResetToken.id == row.id, PasswordResetToken.used_at.is_(None))
                         .values(used_at=now))
    if claimed.rowcount != 1:
        db.rollback()
        raise invalid_link()
    db.execute(update(PasswordResetToken)
               .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
               .values(used_at=now))
    user.password_hash = hash_password(password)
    user.password_changed_at = now  # revokes every older session cookie (contract 2.6, S1-16); same commit as the hash
    db.commit()
    return user
