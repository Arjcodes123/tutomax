"""Paying invoices (S2-15, FR-4.4 to 4.6, 5.3). Owner: Javeria.

Who pays: a student for their own invoices, a parent for the invoices of a linked child (`parent_children`). Another
person's or another academy's invoice is a 404, the same as an unknown id.

Only the webhook changes a payment and the invoice (`handle_webhook`). Starting a payment and the fake card form only
prepare it. The webhook is safe to receive twice: every gateway message is stored once by its own event id.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.billing.calc import invoice_status, money
from app.billing.service import invoice_payload
from app.core.errors import ApiError
from app.email.service import EmailService
from app.invites.security import iso
from app.models import (PAYMENT_FAILED, PAYMENT_PENDING, PAYMENT_SUCCEEDED, Academy, Class, FeeStructure, Invoice,
                        ParentChild, Payment, PaymentEvent, Role, User)
from app.models.base_mixins import utcnow
from app.payments.fake import CardInputError, FakeGateway
from app.payments.gateway import EVENT_SUCCEEDED, GatewayEvent, PaymentGateway, WebhookError, get_gateway

log = logging.getLogger(__name__)
PENDING_MINUTES = 30  # an attempt nobody finished stops blocking after this long (then it counts as failed: expired)


def _not_found(what: str) -> ApiError:
    return ApiError(404, "not_found", f"We could not find that {what}.")


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)  # SQLite returns naive datetimes


# --- who may see and pay what ---

def child_ids(db: Session, user: User) -> list[int]:
    """The students whose invoices this account may see: itself (student) or the linked children (parent)."""
    if user.role == Role.STUDENT:
        return [user.id]
    return list(db.scalars(select(ParentChild.child_user_id).join(User, User.id == ParentChild.child_user_id)
                           .where(ParentChild.parent_user_id == user.id, User.academy_id == user.academy_id)))


def _invoice_query(user: User, student_ids: list[int]):
    return (
        select(Invoice, User.full_name, Class.name)
        .join(User, User.id == Invoice.student_user_id)
        .join(FeeStructure, FeeStructure.id == Invoice.fee_structure_id)
        .outerjoin(Class, Class.id == FeeStructure.class_id)
        .where(Invoice.academy_id == user.academy_id, Invoice.student_user_id.in_(student_ids or [0]))
        .options(selectinload(Invoice.lines))
        .order_by(Invoice.period_start.desc(), Invoice.id.desc()))


def _own_invoice(db: Session, user: User, invoice_id: int):
    row = db.execute(_invoice_query(user, child_ids(db, user)).where(Invoice.id == invoice_id)).first()
    if row is None:
        raise _not_found("invoice")
    return row


def _payment_payload(payment: Payment, number: str | None = None) -> dict:
    return {"id": payment.id, "invoice_id": payment.invoice_id, "invoice_number": number or f"INV-{payment.invoice_id:05d}",
            "gateway": payment.gateway, "reference": payment.reference, "amount": str(money(payment.amount)),
            "currency": payment.currency, "status": payment.status, "failure_code": payment.failure_code,
            "failure_message": payment.failure_message, "created_at": iso(payment.created_at),
            "completed_at": iso(payment.completed_at) if payment.completed_at else None}


def _expire_old_pending(db: Session, invoice_id: int, now: datetime) -> None:
    """A payer who closed the page leaves a pending attempt. After PENDING_MINUTES it is failed (`expired`) so the
    invoice can be paid again; a late success message from the gateway can still turn it into a success."""
    cutoff = now - timedelta(minutes=PENDING_MINUTES)
    for payment in db.scalars(select(Payment).where(Payment.invoice_id == invoice_id,
                                                    Payment.status == PAYMENT_PENDING)):
        if _aware(payment.created_at) < cutoff:
            payment.status, payment.failure_code, payment.completed_at = PAYMENT_FAILED, "expired", now
            payment.failure_message = "This payment was not finished in time. Please try again."
    db.flush()


# --- payer API ---

def list_invoices(db: Session, user: User, today: date, child_user_id: int | None) -> dict:
    """Screen 48. A student sees their own, a parent the linked children's (or one child). Ended enrollments keep
    their past invoices (FR-5.5), nothing is hidden. `amount_owed` adds up unpaid and overdue totals in Python."""
    ids = child_ids(db, user)
    if child_user_id is not None:
        if child_user_id not in ids:
            raise _not_found("student")
        ids = [child_user_id]
    academy = db.get(Academy, user.academy_id)
    owed, rows = Decimal("0"), []
    for invoice, student, cls in db.execute(_invoice_query(user, ids)):
        row = invoice_payload(invoice, student, cls, today)
        row["payable"] = row["status"] != "paid"
        rows.append(row)
        if row["payable"]:
            owed += money(invoice.total)
    return {"currency": academy.currency, "amount_owed": str(money(owed)), "invoices": rows}


def get_invoice(db: Session, user: User, invoice_id: int, today: date) -> dict:
    invoice, student, cls = _own_invoice(db, user, invoice_id)
    payload = invoice_payload(invoice, student, cls, today)
    payload["payable"] = payload["status"] != "paid"
    payload["lines"] = [{"description": line.description, "amount": str(money(line.amount))} for line in invoice.lines]
    payload["payments"] = [_payment_payload(p, payload["number"]) for p in db.scalars(
        select(Payment).where(Payment.invoice_id == invoice.id).order_by(Payment.id.desc()))]
    return payload


def start_payment(db: Session, user: User, invoice_id: int, gateway: PaymentGateway) -> tuple[dict, bool]:
    """Screen 49. Prepares one attempt for the whole invoice total. Returns the payment and whether it is new.
    The payer's own attempt that is still open (pressed twice, page reloaded) is returned again instead of a second
    one. A student and a parent each get their own: only the one who started an attempt may use it."""
    invoice, _, _ = _own_invoice(db, user, invoice_id)
    if invoice.paid_at is not None:
        raise ApiError(409, "invoice_paid", "This invoice is already paid.")
    now = utcnow()
    _expire_old_pending(db, invoice.id, now)
    open_query = select(Payment).where(Payment.invoice_id == invoice.id, Payment.status == PAYMENT_PENDING,
                                       Payment.payer_user_id == user.id,
                                       Payment.gateway == gateway.name).order_by(Payment.id.desc())
    open_one = db.scalar(open_query)
    if open_one is not None:
        db.commit()
        return _with_checkout(open_one, gateway), False
    total = money(invoice.total)
    checkout = gateway.create_checkout(amount=total, currency=invoice.currency,
                                       description=f"Invoice INV-{invoice.id:05d}")
    payment = Payment(academy_id=invoice.academy_id, invoice_id=invoice.id, payer_user_id=user.id,
                      gateway=checkout.provider, reference=checkout.reference, amount=total,
                      currency=invoice.currency, status=PAYMENT_PENDING)
    db.add(payment)
    try:
        db.commit()
    except IntegrityError:  # the same payer asked twice at the same moment: hand out the attempt that got in first
        db.rollback()
        open_one = db.scalar(open_query)
        if open_one is None:
            raise ApiError(409, "conflict", "The payment was changed at the same time. Please try again.") from None
        return _with_checkout(open_one, gateway), False
    return {**_payment_payload(payment), "checkout": {"provider": checkout.provider, "reference": checkout.reference,
                                                     **checkout.data}}, True


def _with_checkout(payment: Payment, gateway: PaymentGateway) -> dict:
    """The open attempt again, with the same checkout data."""
    data = {"charge_url": f"/api/payments/fake/{payment.reference}/charge"} if gateway.name == "fake" else {}
    return {**_payment_payload(payment), "checkout": {"provider": payment.gateway, "reference": payment.reference,
                                                     **data}}


def get_payment(db: Session, user: User, payment_id: int, today: date) -> dict:
    """Screens 50 and 51 read this after the card form: the status, the reason of a failure and the invoice status."""
    payment = db.get(Payment, payment_id)
    if payment is None or payment.payer_user_id != user.id:
        raise _not_found("payment")
    invoice = db.get(Invoice, payment.invoice_id)
    return {**_payment_payload(payment),
            "invoice_status": invoice_status(invoice.paid_at, invoice.due_date, today)}


def fake_charge(db: Session, user: User, reference: str, body: dict, today: date, gateway: FakeGateway,
                mailer: EmailService | None = None) -> dict:
    """The fake hosted card page. Only the person who started the payment may use it, and only while it is open.
    A badly filled form is a 422 and the attempt stays open; a card the fake gateway declines is a normal result that
    comes back by webhook like a real one."""
    payment = db.scalar(select(Payment).where(Payment.gateway == gateway.name, Payment.reference == reference))
    if payment is None or payment.payer_user_id != user.id:
        raise _not_found("payment")
    if payment.status != PAYMENT_PENDING:
        raise ApiError(409, "payment_closed", "This payment is already finished. Start a new one to try again.")
    if db.get(Invoice, payment.invoice_id).paid_at is not None:  # paid meanwhile by another attempt: do not charge
        raise ApiError(409, "invoice_paid", "This invoice is already paid.")
    try:
        message, signature = gateway.charge(
            reference=payment.reference, amount=money(payment.amount), currency=payment.currency,
            card_number=str(body.get("card_number") or ""), expiry=str(body.get("expiry") or ""),
            cvc=str(body.get("cvc") or ""), today=today)
    except CardInputError as exc:
        raise ApiError(422, "validation_error", "Please check the highlighted fields.", fields=exc.fields) from exc
    handle_webhook(db, gateway, message, signature, mailer)  # what the gateway would send to our public address
    db.refresh(payment)
    return get_payment(db, user, payment.id, today)


# --- webhook ---

def handle_webhook(db: Session, gateway: PaymentGateway, body: bytes, signature: str | None,
                   mailer: EmailService | None = None) -> dict:
    """The only place that marks a payment succeeded or failed and an invoice paid.

    Safe to receive twice (the event id is stored once), out of order (a failure after a success changes nothing; a
    success after an expired attempt is applied), and for strangers (a wrong signature is 400 and stores nothing).
    The answer is 200 for everything that was a genuine message, so the gateway does not retry for ever.
    """
    try:
        event = gateway.parse_webhook(body, signature)
    except WebhookError as exc:
        raise ApiError(400, exc.code, exc.message) from exc
    record = PaymentEvent(gateway=gateway.name, event_id=event.event_id, event_type=event.event_type,
                          outcome="received")
    db.add(record)
    try:
        db.flush()
    except IntegrityError:  # the same message again
        db.rollback()
        return {"status": "duplicate"}
    record.outcome, record.detail, record.payment_id = _apply(db, gateway, event)
    db.commit()
    if mailer is not None and record.outcome in ("applied_succeeded", "applied_duplicate_payment"):
        _send_receipt(db, mailer, record.payment_id)
    return {"status": "applied" if record.outcome.startswith("applied") else "ignored", "outcome": record.outcome}


def _send_receipt(db: Session, mailer: EmailService, payment_id: int) -> None:
    """The payer's receipt (FR-4.5), after the payment is committed. Recorded as a notification, so a failed send is
    visible and can be retried (contract 22). Never raises: the money is already booked."""
    from app.notifications.delivery import deliver
    from app.notifications.messages import build_receipt
    from app.models.notifications import EVENT_PAYMENT_RECEIPT
    try:
        payment = db.get(Payment, payment_id)
        invoice = db.get(Invoice, payment.invoice_id)
        deliver(db, mailer, academy_id=invoice.academy_id, user_id=payment.payer_user_id,
                event_type=EVENT_PAYMENT_RECEIPT, reference=f"payment:{payment.id}",
                build=lambda: build_receipt(db, payment))
    except Exception:  # noqa: BLE001
        db.rollback()
        log.exception("Could not send the receipt of payment %s", payment_id)


def _apply(db: Session, gateway: PaymentGateway, event: GatewayEvent) -> tuple[str, str | None, int | None]:
    payment = db.scalar(select(Payment).where(Payment.gateway == gateway.name, Payment.reference == event.reference))
    if payment is None:
        return "ignored_unknown_reference", None, None
    now = utcnow()
    if event.event_type != EVENT_SUCCEEDED:
        if payment.status != PAYMENT_PENDING:  # a failure after a success or after the first failure: nothing changes
            return f"ignored_payment_{payment.status}", None, payment.id
        payment.status, payment.completed_at = PAYMENT_FAILED, now
        payment.failure_code = (event.failure_code or "payment_failed")[:40]
        payment.failure_message = (event.failure_message or "The payment failed. No charge was made.")[:200]
        return "applied_failed", None, payment.id
    if payment.status == PAYMENT_SUCCEEDED:
        return "ignored_payment_succeeded", None, payment.id
    if event.amount is None or money(event.amount) != money(payment.amount) or event.currency != payment.currency:
        # Money that does not match the invoice must never mark it paid. The attempt is closed as failed for a human.
        payment.status, payment.completed_at, payment.failure_code = PAYMENT_FAILED, now, "amount_mismatch"
        payment.failure_message = "The amount paid did not match the invoice. Please contact your academy."
        return "rejected_amount_mismatch", f"event {event.amount} {event.currency}", payment.id
    invoice = db.get(Invoice, payment.invoice_id)
    payment.status, payment.completed_at = PAYMENT_SUCCEEDED, now
    payment.failure_code = payment.failure_message = None
    if invoice.paid_at is not None:
        # A second success for an invoice that is already paid (two attempts finished): both are real money. The first
        # keeps `paid_at`; the second stays visible as a succeeded payment for the academy to refund.
        return "applied_duplicate_payment", "invoice was already paid", payment.id
    invoice.paid_at = now
    return "applied_succeeded", None, payment.id
