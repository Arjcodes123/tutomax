"""Check the email set-up without opening the app (S2-20 support). Owner: Javeria.

    python -m app.email.check                      show which backend is selected and what is missing (sends nothing)
    python -m app.email.check --verify             Brevo only: ask Brevo whether the key works and the sender is verified
    python -m app.email.check --to you@example.com send one real test message with the selected backend

Prints no key, no response body. Exit code 0 fine, 1 something is missing or refused, 2 the send failed.
Written against the Brevo documentation; it has only run against a mocked server (tests/test_email_check.py) because the
owner's key does not exist yet.
"""
from __future__ import annotations

import argparse
import os
import sys

import httpx

from .base import EmailError, EmailMessage
from .brevo import BREVO_URL, BrevoEmailBackend
from .console import ConsoleEmailBackend
from .service import build_backend

SENDERS_URL = "https://api.brevo.com/v3/senders"


def verify_brevo(backend: BrevoEmailBackend) -> list[str]:
    """Problems found by asking Brevo (empty list = key accepted and sender listed and active)."""
    try:
        resp = backend._client.get(SENDERS_URL, headers={"api-key": backend.api_key or "", "accept": "application/json"})
    except (httpx.HTTPError, ValueError) as exc:
        return [f"could not reach Brevo ({type(exc).__name__})"]
    if resp.status_code in (401, 403):
        return [f"Brevo refused the key (HTTP {resp.status_code}): check BREVO_API_KEY, and the IP restriction in Brevo"]
    if resp.status_code != 200:
        return [f"Brevo answered HTTP {resp.status_code} to the sender list"]
    try:
        senders = resp.json().get("senders", [])
    except (ValueError, AttributeError):
        return ["Brevo's sender list could not be read"]
    mine = [s for s in senders if isinstance(s, dict) and str(s.get("email", "")).lower() == backend.sender.lower()]
    if not mine:
        return [f"{backend.sender} is not in your Brevo senders: add and verify it in Brevo (Senders, Domains and IPs)"]
    if not mine[0].get("active", False):
        return [f"{backend.sender} is in Brevo but not verified/active yet: open the mail Brevo sent to it"]
    return []


def main(argv: list[str] | None = None, backend=None, out=None) -> int:
    out = out or sys.stdout
    parser = argparse.ArgumentParser(prog="python -m app.email.check", description="Check the email set-up.")
    parser.add_argument("--verify", action="store_true", help="Brevo only: ask Brevo about the key and the sender")
    parser.add_argument("--to", help="send one test message to this address")
    args = parser.parse_args(argv)
    name = os.environ.get("EMAIL_BACKEND", "console").strip().lower()
    try:
        backend = backend or build_backend()
    except ValueError as exc:
        print(f"EMAIL_BACKEND: {exc}", file=out)
        return 1
    print(f"EMAIL_BACKEND = {name}", file=out)
    problems: list[str] = []
    if isinstance(backend, ConsoleEmailBackend):
        print(f"Console backend: messages are written to {backend.outbox_dir} and shown in Admin > Notifications > "
              "Email preview. Nothing leaves this computer.", file=out)
    elif isinstance(backend, BrevoEmailBackend):
        print(f"BREVO_API_KEY set: {'yes' if backend.api_key else 'NO'}", file=out)
        print(f"BREVO_SENDER set: {'yes (' + backend.sender + ')' if backend.sender else 'NO'}", file=out)
        if not backend.api_key:
            problems.append("BREVO_API_KEY is empty")
        if not backend.sender:
            problems.append("BREVO_SENDER is empty")
        if args.verify and not problems:
            problems += verify_brevo(backend)
            if not problems:
                print("Brevo accepts the key and lists the sender as active.", file=out)
    if problems:
        for line in problems:
            print(f"PROBLEM: {line}", file=out)
        return 1
    if args.to:
        try:
            message = EmailMessage(to=args.to.strip().lower(), subject="Tutomax email test",
                                   body_text="This is a test message from Tutomax. If you can read it, email works.\n",
                                   kind="generic")
            ref = backend.send(message)
        except (EmailError, ValueError) as exc:
            print(f"SEND FAILED: {exc}", file=out)
            return 2
        print(f"Sent. Reference: {ref}", file=out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
