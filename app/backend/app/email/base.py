"""Email service interface (S1-08, NFR-12). No app-specific imports on purpose."""
from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


class EmailError(Exception):
    """Raised when a backend cannot deliver a message."""


@dataclass
class EmailMessage:
    to: str
    subject: str
    body_text: str
    body_html: Optional[str] = None
    # Free-form label so tests/teammates can find a message: "otp", "invite", "password_reset".
    kind: str = "generic"
    # Machine-readable extras (e.g. {"otp": "123456"}). Console backend writes them to the outbox.
    meta: dict = field(default_factory=dict)
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if not self.to or "@" not in self.to:
            raise ValueError(f"invalid recipient address: {self.to!r}")
        if not self.subject:
            raise ValueError("subject must not be empty")


class EmailBackend(ABC):
    """A transport. Implementations: ConsoleEmailBackend (dev/tests), BrevoEmailBackend (stub)."""

    @abstractmethod
    def send(self, message: EmailMessage) -> str:
        """Deliver the message and return a delivery reference (outbox filename or provider id)."""
