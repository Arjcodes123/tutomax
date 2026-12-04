"""Payments (S2-15, FR-4.4 to 4.6, NFR-12). Owner: Javeria.

A `Payment` is one attempt to pay one invoice through a gateway. A failed attempt stays as a row (the history of
screen 25); a retry is a new row. The invoice is paid when one attempt has `succeeded`: `invoices.paid_at` is set
by the webhook handler only (`app.payments.service`). `PaymentEvent` stores every gateway message once, by the
gateway's own event id, so a message that arrives twice changes nothing.
"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.base_mixins import TimestampMixin

PAYMENT_PENDING = "pending"
PAYMENT_SUCCEEDED = "succeeded"
PAYMENT_FAILED = "failed"
PAYMENT_STATUSES = (PAYMENT_PENDING, PAYMENT_SUCCEEDED, PAYMENT_FAILED)


class Payment(TimestampMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (
        UniqueConstraint("gateway", "reference", name="uq_payment_reference"),
        CheckConstraint("status IN ('pending', 'succeeded', 'failed')", name="ck_payment_status"),
        CheckConstraint("amount > 0", name="ck_payment_amount"),
        # One open attempt per invoice, payer and gateway, also for two requests at the same moment (migration 0007).
        Index("uq_payment_open_attempt", "invoice_id", "payer_user_id", "gateway", unique=True,
              sqlite_where=text("status = 'pending'"), postgresql_where=text("status = 'pending'")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    academy_id: Mapped[int] = mapped_column(ForeignKey("academies.id"), index=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"), index=True)
    payer_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)  # the student or the parent
    gateway: Mapped[str] = mapped_column(String(20))  # "fake" now; "paddle" later
    reference: Mapped[str] = mapped_column(String(64))  # our reference at the gateway
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))  # copy of the invoice total at the time
    currency: Mapped[str] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(String(10), default=PAYMENT_PENDING, index=True)
    failure_code: Mapped[str | None] = mapped_column(String(40))
    failure_message: Mapped[str | None] = mapped_column(String(200))  # safe to show to the payer
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PaymentEvent(TimestampMixin, Base):
    """One message from a gateway. `event_id` is unique per gateway: the second delivery is recognised and ignored."""
    __tablename__ = "payment_events"
    __table_args__ = (UniqueConstraint("gateway", "event_id", name="uq_payment_event"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    gateway: Mapped[str] = mapped_column(String(20))
    event_id: Mapped[str] = mapped_column(String(64))
    event_type: Mapped[str] = mapped_column(String(40))
    payment_id: Mapped[int | None] = mapped_column(ForeignKey("payments.id"), index=True)
    outcome: Mapped[str] = mapped_column(String(40))  # applied, ignored_*, rejected_*
    detail: Mapped[str | None] = mapped_column(Text)
