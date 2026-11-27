"""Token and password helpers for invites, OTP and (later) reset. Secrets are stored hashed only."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timezone

from app.core.config import get_settings
from app.core.security import hash_password, verify_password  # noqa: F401  (argon2, Abdul Rehman Javaid)
from app.core.security import password_problem as core_password_problem


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_otp(user_id: int, code: str) -> str:
    """HMAC with the server secret: a 6-digit code would be trivial to brute-force from a plain sha256."""
    key = get_settings().secret_key.encode("utf-8")
    return hmac.new(key, f"{user_id}:{code}".encode("utf-8"), hashlib.sha256).hexdigest()


def password_problem(password: str, confirm: str) -> dict[str, str]:
    """Field errors for a set-password form. The rule itself lives in app.core.security (one rule for everyone)."""
    fields: dict[str, str] = {}
    problem = core_password_problem(password)
    if problem:
        fields["password"] = problem
    if password != confirm:
        fields["confirm_password"] = "Passwords do not match."
    return fields


def as_utc(dt: datetime) -> datetime:
    """SQLite hands back naive datetimes; treat them as UTC."""
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def iso(dt: datetime) -> str:
    return as_utc(dt).strftime("%Y-%m-%dT%H:%M:%SZ")
