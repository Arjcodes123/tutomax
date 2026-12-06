"""Notifications (S2-19, FR-6.1, 6.2, 6.5; SRS data model `Notification`). Written by Javeria; Abdul Rehman Javaid owns
the models package and may move or rename this.

One row per outbound message to one user over one channel, with what happened to it. No address, subject or body is
stored: they can be rebuilt from the user and the thing the message is about (`reference`).
"""
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.base_mixins import TimestampMixin

CHANNEL_EMAIL = "email"
NOTIFY_PENDING = "pending"  # claimed, outcome not written (a run that stopped in the middle)
NOTIFY_SENT = "sent"  # the email backend accepted it; delivery to the inbox is not known
NOTIFY_FAILED = "failed"

EVENT_ABSENCE = "attendance_absent"
EVENT_FEE_DUE_SOON = "fee_due_soon"
EVENT_FEE_OVERDUE = "fee_overdue"
EVENT_FEE_MANUAL = "fee_reminder_manual"  # the admin's button (13.4)
EVENT_PAYMENT_RECEIPT = "payment_receipt"  # to the payer when a payment succeeds (FR-4.5)
EVENT_REPORT_READY = "report_ready"  # automatic, once per academy and month (contract 22)
EVENT_REPORT_MANUAL = "report_ready_manual"  # the admin asks for the link of one report


class Notification(TimestampMixin, Base):
    __tablename__ = "notifications"
    __table_args__ = (
        # An automatic message goes once per person and thing. NULL (the manual reminder) may repeat.
        UniqueConstraint("user_id", "event_type", "once_key", name="uq_notification_once"),
        CheckConstraint("status IN ('pending', 'sent', 'failed')", name="ck_notification_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    academy_id: Mapped[int] = mapped_column(ForeignKey("academies.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)  # who the message is for
    event_type: Mapped[str] = mapped_column(String(30))
    channel: Mapped[str] = mapped_column(String(10), default=CHANNEL_EMAIL)
    status: Mapped[str] = mapped_column(String(10), default=NOTIFY_PENDING, index=True)
    reference: Mapped[str] = mapped_column(String(80))  # "invoice:12" or "session:5:student:9"
    once_key: Mapped[str | None] = mapped_column(String(80))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # S2-19 Day 8 (migration 0008): how many sends were tried, when the last one was, and why it failed (a short code).
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    last_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(40))
    # Day 8 round 2 (migration 0011): when the person opened it in the in-app Alerts list (contract 23). Null = unread.
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
