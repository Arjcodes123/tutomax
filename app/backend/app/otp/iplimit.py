"""Small in-memory per-IP rate limit for the public OTP / forgot-password endpoints (S1-16).

Why: the OTP and reset limits are per account, so one client could still hammer many accounts (or many guesses
across addresses). This adds a ceiling per client address. The count does not depend on whether the email exists,
so a 429 here leaks nothing about accounts.

Limits (sliding window, counted in the database table `rate_hits`, so a restart does not clear them and every server
process shares them; S2-23, migration 0010):
  otp verify      20 requests / 10 minutes / IP
  otp resend      10 requests / hour / IP
  forgot-password 10 requests / hour / IP
  tutor sign-up   10 requests / hour / IP (NFR-14: the academy code cannot be found by guessing)
The IP is `request.client.host`. We do NOT trust X-Forwarded-For (anyone can forge it). Behind the Vite dev proxy
or a reverse proxy every request therefore shares one IP: fine for dev, and the proxy setup must be revisited for
production. Set TUTOMAX_DISABLE_IP_LIMITS=1 to switch the limits off (browser test runs from one machine).
"""
from __future__ import annotations

import os

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.invites.errors import ApiError
from app.otp import ratestore


def reset_ip_limits() -> None:
    """For tests: forget every count made so far (the counts are rows in `rate_hits`)."""
    ratestore.forget_everything_before_now()


def ip_limit(name: str, max_requests: int, window_seconds: int):
    """Build a FastAPI dependency that allows `max_requests` per `window_seconds` per client IP."""

    def dependency(request: Request, db: Session = Depends(get_db)) -> None:
        if os.getenv("TUTOMAX_DISABLE_IP_LIMITS") == "1":
            return
        ip = request.client.host if request.client else "unknown"
        wait = ratestore.hit(db, name, ip, max_requests, window_seconds)
        if wait is not None:
            raise ApiError(429, "rate_limited", "Too many requests from this device. Please try again later.",
                           headers={"Retry-After": str(wait)}, retry_after_seconds=wait)

    return dependency


verify_ip_limit = ip_limit("otp_verify", 20, 10 * 60)
resend_ip_limit = ip_limit("otp_resend", 10, 3600)
forgot_ip_limit = ip_limit("forgot_password", 10, 3600)
signup_ip_limit = ip_limit("tutor_signup", 10, 3600)
