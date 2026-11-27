"""Brevo transactional email adapter (Sprint 2 prep, Day 7). Selected with EMAIL_BACKEND=brevo.

Status: implemented against the mocked HTTP layer only (tests/test_email_brevo.py). It has NOT been run against the
real Brevo API (no account/key yet), and the default backend stays `console`. Sprint 1 flows are untouched.
Reference: https://developers.brevo.com/reference/sendtransacemail
"""
from __future__ import annotations

import httpx

from .base import EmailBackend, EmailError, EmailMessage

BREVO_URL = "https://api.brevo.com/v3/smtp/email"


class BrevoEmailBackend(EmailBackend):
    def __init__(self, api_key: str | None = None, sender: str = "no-reply@tutomax.example",
                 client: httpx.Client | None = None, timeout: float = 10.0) -> None:
        self.api_key = (api_key or "").strip() or None  # a pasted key often carries a space or line break
        self.sender = sender.strip()
        # `client` is the test seam: tests pass an httpx.Client with a MockTransport.
        self._client = client or httpx.Client(timeout=timeout)

    def send(self, message: EmailMessage) -> str:
        if not self.api_key:
            raise EmailError("BREVO_API_KEY is not set; use EMAIL_BACKEND=console or set the key")
        if not self.sender:
            raise EmailError("BREVO_SENDER is not set; Brevo only accepts a verified sender address")
        payload: dict = {
            "sender": {"email": self.sender},
            "to": [{"email": message.to}],
            "subject": message.subject,
            "textContent": message.body_text,
        }
        if message.body_html:
            payload["htmlContent"] = message.body_html
        try:
            resp = self._client.post(BREVO_URL, json=payload,
                                     headers={"api-key": self.api_key, "accept": "application/json"})
        except (httpx.HTTPError, ValueError) as exc:  # ValueError: a key that cannot be put in a header
            # type name only: the exception text can contain the URL or headers
            raise EmailError(f"Brevo request failed: {type(exc).__name__}") from None
        if resp.status_code != 201:
            # never include the response body, key or message content in the error
            raise EmailError(f"Brevo rejected the message (HTTP {resp.status_code})")
        try:
            return str(resp.json()["messageId"])
        except (ValueError, KeyError, TypeError):
            raise EmailError("Brevo answered 201 without a messageId") from None
