"""The PaymentGateway interface (S2-15, NFR-12). The rest of the system only knows this file; a real gateway (Paddle
sandbox, later) is a new class with the same two methods, chosen by `TUTOMAX_PAYMENT_GATEWAY`.

How a payment runs, the same for every gateway:
1. `create_checkout`: we ask the gateway to prepare a payment for one amount and keep its `reference`.
2. The payer completes it at the gateway (a hosted page, an overlay; for the fake one our own charge endpoint).
3. The gateway calls our webhook. `parse_webhook` checks the signature and turns the message into a `GatewayEvent`.
   Only the webhook changes a payment and the invoice. A redirect or the browser's word counts for nothing.
"""
from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal

EVENT_SUCCEEDED = "payment.succeeded"
EVENT_FAILED = "payment.failed"
EVENT_TYPES = (EVENT_SUCCEEDED, EVENT_FAILED)


class WebhookError(Exception):
    """The message is not from the gateway (bad or missing signature, too old) or cannot be read."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


@dataclass(frozen=True)
class Checkout:
    """What the payer's page needs to finish a payment. `data` is gateway specific (for the fake gateway the URL
    that takes the test card)."""
    provider: str
    reference: str
    data: dict = field(default_factory=dict)


@dataclass(frozen=True)
class GatewayEvent:
    event_id: str  # the gateway's own id, unique: the same message twice is recognised by it
    event_type: str  # EVENT_SUCCEEDED or EVENT_FAILED
    reference: str  # what create_checkout returned
    amount: Decimal | None = None
    currency: str | None = None
    failure_code: str | None = None
    failure_message: str | None = None  # safe to show to the payer


class PaymentGateway(ABC):
    name: str

    @abstractmethod
    def create_checkout(self, *, amount: Decimal, currency: str, description: str) -> Checkout:
        """Prepare a payment. Returns a new unique reference."""

    @abstractmethod
    def parse_webhook(self, body: bytes, signature: str | None) -> GatewayEvent:
        """Verify the signature over the raw body and read the message. Raises WebhookError."""


_override: PaymentGateway | None = None


def set_gateway(gateway: PaymentGateway | None) -> None:
    """Tests (and later a startup hook) replace the gateway; None goes back to the setting."""
    global _override
    _override = gateway


def gateway_name() -> str:
    return (os.getenv("TUTOMAX_PAYMENT_GATEWAY") or "fake").strip().lower()


def get_gateway(name: str | None = None) -> PaymentGateway:
    """The gateway in use. `fake` needs no keys and no network; any other name needs its own adapter (none exists yet:
    the Paddle sandbox needs the owner's keys). Raises LookupError for a gateway that is not available."""
    if _override is not None and name in (None, _override.name):
        return _override
    wanted = name or gateway_name()
    if wanted == "fake":
        from app.payments.fake import get_fake_gateway
        return get_fake_gateway()
    raise LookupError(f"Payment gateway '{wanted}' is not available.")
