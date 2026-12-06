"""Read the console outbox for the "Email preview" page (contract 21). Owner: Javeria.

Only the console backend writes files. Academy Admins see the messages of their own academy only; a Platform Admin sees
all. The messages contain one-time codes and links on purpose (that is what a demo shows), which is why nothing here
works when the real mail backend (Brevo) is in use.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.email.brevo import BrevoEmailBackend
from app.email.console import ConsoleEmailBackend
from app.email.service import get_email_service
from app.models import Invitation, Role, User

MAX_FILES = 500
KIND_LABELS = {
    "otp": "Sign-up code", "invite": "Invitation", "password_reset": "Password reset", "signup_notice": "Account exists notice",
    "signup_unfinished": "Finish sign-up", "join_approved": "Application approved", "join_rejected": "Application rejected",
    "invoice_reminder": "Fee reminder", "attendance_alert": "Absence alert", "payment_receipt": "Payment receipt",
    "report_ready": "Report ready", "generic": "Message",
}
_URL = re.compile(r"https?://[^\s<>\"']+")


def backend_status() -> dict:
    backend = get_email_service().backend
    name = "brevo" if isinstance(backend, BrevoEmailBackend) else "console" if isinstance(backend, ConsoleEmailBackend) \
        else type(backend).__name__
    key = bool(getattr(backend, "api_key", None) or os.environ.get("BREVO_API_KEY", "").strip())
    sender = bool(getattr(backend, "sender", None) or os.environ.get("BREVO_SENDER", "").strip())
    return {"backend": name, "brevo": {"key_set": key, "sender_set": sender}}


def outbox_dir() -> Path | None:
    backend = get_email_service().backend
    return backend.outbox_dir if isinstance(backend, ConsoleEmailBackend) else None


def links_in(text: str) -> list[dict]:
    out = []
    for raw in _URL.findall(text or ""):
        url = raw.rstrip(".,;:)")
        out.append({"url": url, "path": urlparse(url).path or "/"})
    return out


def _read(directory: Path) -> list[dict]:
    files = sorted(directory.glob("*.json"), reverse=True)[:MAX_FILES]
    messages = []
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not isinstance(data.get("to"), str) or not data["to"]:
                continue
        except (OSError, ValueError):
            continue
        meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
        kind = str(data.get("kind") or "generic")
        body = str(data.get("body_text") or "")
        messages.append({"id": str(data.get("id") or path.stem), "created_at": str(data.get("created_at") or ""),
                         "kind": kind, "kind_label": KIND_LABELS.get(kind, kind.replace("_", " ").capitalize()),
                         "to": data["to"], "subject": str(data.get("subject") or ""), "body_text": body,
                         "links": links_in(body), "_academy_id": meta.get("academy_id")})
    messages.sort(key=lambda m: (m["created_at"], m["id"]), reverse=True)
    return messages


def _academy_addresses(db: Session, admin: User) -> set[str]:
    people = db.scalars(select(User.email).where(User.academy_id == admin.academy_id,
                                                 User.role.notin_([Role.ACADEMY_ADMIN, Role.PLATFORM_ADMIN]))).all()
    invited = db.scalars(select(Invitation.email).where(Invitation.academy_id == admin.academy_id,
                                                        Invitation.role != Role.ACADEMY_ADMIN)).all()
    return {e.lower() for e in [*people, *invited]} | {admin.email.lower()}


def list_outbox(db: Session, viewer: User, kind: str | None, to: str | None, limit: int, offset: int) -> dict:
    status = backend_status()
    base = {**status, "enabled": False, "note": None, "total": 0, "kinds": [], "messages": []}
    directory = outbox_dir()
    if directory is None:
        base["note"] = ("Email goes out through the real mail service, so there is no outbox to show. "
                        "Look in the mail inbox of the person instead.")
        return base
    messages = _read(directory) if directory.exists() else []
    if viewer.role == Role.ACADEMY_ADMIN:
        mine = _academy_addresses(db, viewer)
        messages = [m for m in messages if m["to"].lower() in mine or m["_academy_id"] == viewer.academy_id]
    kinds = sorted({m["kind"] for m in messages})
    if kind:
        messages = [m for m in messages if m["kind"] == kind]
    if to:
        messages = [m for m in messages if to.lower() in m["to"].lower()]
    page = [{k: v for k, v in m.items() if not k.startswith("_")} for m in messages[offset:offset + limit]]
    return {**base, "enabled": True, "total": len(messages), "kinds": kinds, "messages": page}
