"""Dev/test backend: writes each message as JSON into app/backend/outbox/."""
from __future__ import annotations

import json
import os
from pathlib import Path

from ..core.config import get_settings
from .base import EmailBackend, EmailError, EmailMessage

# app/backend/app/email/console.py -> parents[2] == app/backend
DEFAULT_OUTBOX = Path(__file__).resolve().parents[2] / "outbox"


def default_outbox_dir() -> Path:
    # One source of truth: core/config.py (TUTOMAX_OUTBOX_DIR, default app/backend/outbox).
    return get_settings().outbox_dir


class ConsoleEmailBackend(EmailBackend):
    def __init__(self, outbox_dir: Path | str | None = None) -> None:
        self.outbox_dir = Path(outbox_dir) if outbox_dir else default_outbox_dir()

    def send(self, message: EmailMessage) -> str:
        try:
            self.outbox_dir.mkdir(parents=True, exist_ok=True)
            stamp = message.created_at.strftime("%Y%m%dT%H%M%S%fZ")
            name = f"{stamp}_{message.kind}_{message.id[:8]}.json"
            payload = {
                "id": message.id,
                "created_at": message.created_at.isoformat(),
                "kind": message.kind,
                "to": message.to,
                "subject": message.subject,
                "body_text": message.body_text,
                "body_html": message.body_html,
                "meta": message.meta,
            }
            (self.outbox_dir / name).write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError as exc:
            raise EmailError(f"could not write outbox file: {exc}") from exc
        return name

    # Helpers for tests and teammates (e.g. read the OTP that was "emailed").
    def list_messages(self, to: str | None = None, kind: str | None = None) -> list[dict]:
        if not self.outbox_dir.exists():
            return []
        out = []
        for p in sorted(self.outbox_dir.glob("*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            if (to is None or data["to"].lower() == to.lower()) and (kind is None or data["kind"] == kind):
                out.append(data)
        return out

    def latest(self, to: str | None = None, kind: str | None = None) -> dict | None:
        msgs = self.list_messages(to, kind)
        return msgs[-1] if msgs else None

    def clear(self) -> None:
        if self.outbox_dir.exists():
            for p in self.outbox_dir.glob("*.json"):
                p.unlink()
