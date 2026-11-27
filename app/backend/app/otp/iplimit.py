"""Small in-memory per-IP rate limit for the public OTP / forgot-password endpoints (S1-16).

Why: the OTP and reset limits are per account, so one client could still hammer many accounts (or many guesses
across addresses). This adds a ceiling per client address. The count does not depend on whether the email exists,
so a 429 here leaks nothing about accounts.

Limits (sliding window, in memory, per process; a restart clears them, same trade-off as the login lockout):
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
import threading
import time
from collections import deque

from fastapi import Request

from app.invites.errors import ApiError

_MAX_KEYS = 5000
_hits: dict[tuple[str, str], deque] = {}
_lock = threading.Lock()


def reset_ip_limits() -> None:
    with _lock:
        _hits.clear()


def ip_limit(name: str, max_requests: int, window_seconds: int):
    """Build a FastAPI dependency that allows `max_requests` per `window_seconds` per client IP."""

    def dependency(request: Request) -> None:
        if os.getenv("TUTOMAX_DISABLE_IP_LIMITS") == "1":
            return
        ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        key = (name, ip)
        with _lock:
            if len(_hits) > _MAX_KEYS:  # bound memory: drop idle keys
                for k in [k for k, q in _hits.items() if not q or now - q[-1] > window_seconds]:
                    del _hits[k]
            q = _hits.setdefault(key, deque())
            while q and now - q[0] > window_seconds:
                q.popleft()
            if len(q) >= max_requests:
                wait = int(window_seconds - (now - q[0])) + 1
                raise ApiError(429, "rate_limited", "Too many requests from this device. Please try again later.",
                               headers={"Retry-After": str(wait)}, retry_after_seconds=wait)
            q.append(now)

    return dependency


verify_ip_limit = ip_limit("otp_verify", 20, 10 * 60)
resend_ip_limit = ip_limit("otp_resend", 10, 3600)
forgot_ip_limit = ip_limit("forgot_password", 10, 3600)
signup_ip_limit = ip_limit("tutor_signup", 10, 3600)
