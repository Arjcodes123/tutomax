"""FakeGateway: a test-mode gateway that needs no keys, no network and no account (S2-15, FR-4.4 to 4.6).

It behaves as a live one does where it matters: the payment is finished away from our code, the result comes back as
a signed webhook message, a decline is a normal result, and the same message can arrive twice. The "hosted page" is
our own charge endpoint (`/api/payments/fake/{reference}/charge`, screen 49), which takes the test card and then
sends the signed message to our webhook handler.

Test cards (no real card number is ever accepted):
  4242 4242 4242 4242  succeeds         5555 5555 5555 4444  succeeds
  4000 0000 0000 0002  declined         4000 0000 0000 9995  insufficient funds
  4000 0000 0000 0069  expired card     4000 0000 0000 0127  wrong security code
  any other number     declined as "not a test card"
Not for production: a real gateway adapter replaces it (README, S2-25).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import time
import uuid
from datetime import date
from decimal import Decimal

from app.payments.gateway import (EVENT_FAILED, EVENT_SUCCEEDED, EVENT_TYPES, Checkout, GatewayEvent, PaymentGateway,
                                  WebhookError)

TOLERANCE_SECONDS = 300  # a message older than this is refused: a recorded one cannot be replayed later

SUCCESS_CARDS = {"4242424242424242", "5555555555554444"}
DECLINES = {
    "4000000000000002": ("card_declined", "Your card was declined. No charge was made."),
    "4000000000009995": ("insufficient_funds", "Your card has insufficient funds. No charge was made."),
    "4000000000000069": ("expired_card", "Your card has expired. No charge was made."),
    "4000000000000127": ("incorrect_cvc", "The security code is wrong. No charge was made."),
}
NOT_A_TEST_CARD = ("not_a_test_card", "This is test mode: use a test card. No charge was made.")


class CardInputError(ValueError):
    """The card form is not filled in properly (nothing was sent to the gateway); `fields` names the fields."""

    def __init__(self, fields: dict[str, str]) -> None:
        super().__init__("card input")
        self.fields = fields


def check_card_form(card_number: str, expiry: str, cvc: str, today: date) -> str:
    """Format checks a real gateway page does before it takes a payment. Returns the digits of the number."""
    fields: dict[str, str] = {}
    digits = re.sub(r"[ -]", "", card_number or "")
    if not re.fullmatch(r"\d{13,19}", digits):
        fields["card_number"] = "Enter the card number, digits only."
    match = re.fullmatch(r"(\d{2})\s*/\s*(\d{2})", (expiry or "").strip())
    if not match or not 1 <= int(match.group(1)) <= 12:
        fields["expiry"] = "Enter the expiry as MM/YY."
    elif (2000 + int(match.group(2)), int(match.group(1))) < (today.year, today.month):
        fields["expiry"] = "This card has expired."
    if not re.fullmatch(r"\d{3,4}", (cvc or "").strip()):
        fields["cvc"] = "Enter the 3 or 4 digit security code."
    if fields:
        raise CardInputError(fields)
    return digits


class FakeGateway(PaymentGateway):
    name = "fake"

    def __init__(self, secret: str | None = None) -> None:
        # Random for each process unless set: nobody outside can forge a webhook message, and the charge endpoint
        # signs with the same secret in the same process. Set it to use an external webhook simulator.
        self._secret = (secret or os.getenv("TUTOMAX_FAKE_GATEWAY_SECRET") or secrets.token_hex(32)).encode()

    # --- PaymentGateway ---

    def create_checkout(self, *, amount: Decimal, currency: str, description: str) -> Checkout:
        reference = "FAKE-" + uuid.uuid4().hex[:24].upper()
        return Checkout(self.name, reference, {"charge_url": f"/api/payments/fake/{reference}/charge"})

    def parse_webhook(self, body: bytes, signature: str | None) -> GatewayEvent:
        parts = dict(p.split("=", 1) for p in (signature or "").split(";") if "=" in p)
        stamp, given = parts.get("ts", ""), parts.get("h1", "")
        if not stamp.isdigit() or not given:
            raise WebhookError("invalid_signature", "The signature is missing or malformed.")
        if not hmac.compare_digest(self._digest(stamp, body), given):
            raise WebhookError("invalid_signature", "The signature does not match.")
        if abs(time.time() - int(stamp)) > TOLERANCE_SECONDS:
            raise WebhookError("invalid_signature", "The message is too old.")
        try:
            data = json.loads(body)
            event_type = data["type"]
            if event_type not in EVENT_TYPES:
                raise WebhookError("unsupported_event", "This event type is not handled.")
            amount = Decimal(str(data["amount"])) if data.get("amount") is not None else None
            return GatewayEvent(event_id=str(data["id"])[:64], event_type=event_type,
                                reference=str(data["reference"])[:64], amount=amount, currency=data.get("currency"),
                                failure_code=data.get("failure_code"), failure_message=data.get("failure_message"))
        except WebhookError:
            raise
        except Exception as exc:  # noqa: BLE001 - any shape problem is a bad message, never a 500
            raise WebhookError("invalid_payload", "The message cannot be read.") from exc

    # --- the fake "hosted page" side ---

    def _digest(self, stamp: str, body: bytes) -> str:
        return hmac.new(self._secret, stamp.encode() + b"." + body, hashlib.sha256).hexdigest()

    def sign(self, body: bytes, stamp: int | None = None) -> str:
        stamp_text = str(int(time.time()) if stamp is None else stamp)
        return f"ts={stamp_text};h1={self._digest(stamp_text, body)}"

    def charge(self, *, reference: str, amount: Decimal, currency: str, card_number: str, expiry: str, cvc: str,
               today: date) -> tuple[bytes, str]:
        """The payer gave a test card. Returns the webhook message the gateway would send, and its signature.
        Raises CardInputError for a badly filled form (then no message exists: the payer fixes the form)."""
        digits = check_card_form(card_number, expiry, cvc, today)
        event: dict = {"id": "evt_" + uuid.uuid4().hex[:24], "reference": reference, "amount": str(amount),
                       "currency": currency}
        if digits in SUCCESS_CARDS:
            event["type"] = EVENT_SUCCEEDED
        else:
            code, message = DECLINES.get(digits, NOT_A_TEST_CARD)
            event.update(type=EVENT_FAILED, failure_code=code, failure_message=message)
        body = json.dumps(event, sort_keys=True).encode()
        return body, self.sign(body)


_instance: FakeGateway | None = None


def get_fake_gateway() -> FakeGateway:
    global _instance
    if _instance is None:
        _instance = FakeGateway()
    return _instance
