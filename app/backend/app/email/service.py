"""EmailService: what the rest of the app calls. Picks a backend from EMAIL_BACKEND."""
from __future__ import annotations

import logging
import os

from .base import EmailBackend, EmailError, EmailMessage
from .brevo import BrevoEmailBackend
from .console import ConsoleEmailBackend

log = logging.getLogger("tutomax.email")


class EmailService:
    def __init__(self, backend: EmailBackend) -> None:
        self.backend = backend

    def send(self, message: EmailMessage) -> str:
        ref = self.backend.send(message)
        # Never log body or meta: they can contain OTPs and reset links.
        log.info("email sent kind=%s ref=%s", message.kind, ref)
        return ref

    def send_safe(self, message: EmailMessage) -> bool:
        """Send, but never raise EmailError: log (kind only, no address, body or meta) and return False.

        For call sites whose HTTP answer must not depend on delivery (invite, OTP, reset): the DB row is already
        committed, the user can ask again (Resend, forgot password, a new invite) and no 500 reaches the browser.
        """
        try:
            self.send(message)
            return True
        except EmailError as exc:
            log.error("email NOT sent kind=%s error=%s", message.kind, exc)
            return False


def build_backend(name: str | None = None) -> EmailBackend:
    name = (name or os.environ.get("EMAIL_BACKEND", "console")).strip().lower()
    if name == "console":
        return ConsoleEmailBackend()
    if name == "brevo":
        # No default sender here: without a verified one every send fails with a clear log line.
        return BrevoEmailBackend(api_key=os.environ.get("BREVO_API_KEY"), sender=os.environ.get("BREVO_SENDER", ""))
    raise ValueError(f"unknown EMAIL_BACKEND: {name!r}")


_service: EmailService | None = None


def get_email_service() -> EmailService:
    """FastAPI dependency: Depends(get_email_service). Override in tests via set_email_service()."""
    global _service
    if _service is None:
        _service = EmailService(build_backend())
    return _service


def set_email_service(service: EmailService | None) -> None:
    global _service
    _service = service
