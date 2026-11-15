"""Password hashing (argon2id) and session tokens (JWT in an HttpOnly cookie)."""
import re
from datetime import datetime, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import get_settings

_hasher = PasswordHasher()  # argon2id with the library's recommended parameters


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    """False for a wrong password, a missing hash or a malformed hash. Never raises."""
    if not password_hash:
        return False
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


_DUMMY_HASH = hash_password("not-a-real-password")


def burn_password_check(password: str) -> None:
    """Spend the same time as a real check, so unknown emails are not detectable by timing."""
    verify_password(password, _DUMMY_HASH)


MAX_PASSWORD_LENGTH = 128  # review S1-05/07 (Day 6): stops megabyte-sized passwords being hashed (cheap DoS)


def password_problem(password: str) -> str | None:
    """Password rule (contract open question 1): 8+ chars, one letter, one digit. None = OK."""
    if len(password) < 8:
        return "Must be at least 8 characters."
    if len(password) > MAX_PASSWORD_LENGTH:
        return f"Must be at most {MAX_PASSWORD_LENGTH} characters."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Must contain at least one letter and one digit."
    return None


def _ts(dt: datetime) -> int:
    return int(dt.timestamp())


def pwd_stamp(user) -> int:
    """Session-revocation stamp (S1-16): epoch seconds of `user.password_changed_at`, 0 if never changed.
    SQLite hands datetimes back without a timezone, so a naive value is read as UTC."""
    changed = getattr(user, "password_changed_at", None)
    if changed is None:
        return 0
    if changed.tzinfo is None:
        changed = changed.replace(tzinfo=timezone.utc)
    return _ts(changed)


def create_session_token(user_id: int, now: datetime | None = None, issued_at: datetime | None = None,
                         pwd: int = 0) -> str:
    """`last` = last activity (refreshed on every request, drives the idle timeout).
    `iat` = login time; `exp` = hard cap so a session cannot live forever even if always active.
    `pwd` = the user's password-change stamp at issue time; a later password change makes it differ,
    which revokes the token (see deps.get_current_user). Use `session_token_for(user)` when you have the user."""
    s = get_settings()
    now = now or datetime.now(timezone.utc)
    issued_at = issued_at or now
    payload = {"sub": str(user_id), "iat": _ts(issued_at), "last": _ts(now), "pwd": pwd,
               "exp": _ts(issued_at) + s.absolute_session_hours * 3600}
    return jwt.encode(payload, s.secret_key, algorithm=s.jwt_algorithm)


def session_token_for(user, now: datetime | None = None, issued_at: datetime | None = None) -> str:
    return create_session_token(user.id, now=now, issued_at=issued_at, pwd=pwd_stamp(user))


def decode_session_token(token: str) -> dict:
    """Raises jwt.ExpiredSignatureError (absolute limit) or jwt.InvalidTokenError."""
    s = get_settings()
    return jwt.decode(token, s.secret_key, algorithms=[s.jwt_algorithm],
                      options={"require": ["sub", "exp", "last"]})
