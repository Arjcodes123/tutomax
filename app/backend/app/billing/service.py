"""Fee structures and the Academy Admin's view of invoices (contract 13.4, FR-4.1, 4.7). Owner: Javeria.

Everything is filtered by the admin's own academy: another academy's id and an unknown id are the same 404.
Amounts go out as strings with 2 decimals. Paid / unpaid / overdue is derived (`calc.invoice_status`), never stored.

Known limit: the duplicate-name check reads then writes, so two identical creates in the same instant could both pass.
"""
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.billing.calc import INVOICE_STATUSES, invoice_status, money
from app.billing.schemas import FeeIn
from app.core.errors import ApiError
from app.email.service import EmailService
from app.email.templates import invoice_reminder_email
from app.invites.security import iso
from app.invites.service import frontend_url
from app.models import Academy, Class, FeeStructure, Invoice, Payment, Role, User
from app.models.notifications import EVENT_FEE_MANUAL, NOTIFY_SENT
from app.notifications.delivery import deliver


def _not_found(what: str) -> ApiError:
    return ApiError(404, "not_found", f"We could not find that {what}.")


# --- fee structures ---

def _fee_payload(fee: FeeStructure, class_name: str | None) -> dict:
    return {"id": fee.id, "name": fee.name, "class_id": fee.class_id, "class_name": class_name,
            "amount": str(money(fee.amount)), "billing_cycle": fee.billing_cycle, "is_active": fee.is_active}


def _class_name(db: Session, class_id: int | None) -> str | None:
    return None if class_id is None else db.scalar(select(Class.name).where(Class.id == class_id))


def _fee(db: Session, admin: User, fee_id: int) -> FeeStructure:
    fee = db.get(FeeStructure, fee_id)
    if fee is None or fee.academy_id != admin.academy_id:
        raise _not_found("fee")
    return fee


def list_fees(db: Session, admin: User) -> dict:
    """Screen 22: active and deactivated, by name. The tax rate is the academy's, read only here (screen 23)."""
    academy = db.get(Academy, admin.academy_id)
    rows = db.execute(
        select(FeeStructure, Class.name).outerjoin(Class, Class.id == FeeStructure.class_id)
        .where(FeeStructure.academy_id == admin.academy_id)
        .order_by(func.lower(FeeStructure.name), FeeStructure.id)).all()
    return {"currency": academy.currency, "tax_rate": str(money(academy.tax_rate)),
            "fee_structures": [_fee_payload(fee, class_name) for fee, class_name in rows]}


def _check_class(db: Session, admin: User, class_id: int | None, current: int | None = None) -> None:
    """A new choice must be an active class of the academy. Keeping the fee's current class is always allowed."""
    if class_id is None:
        return
    cls = db.get(Class, class_id)
    if cls is None or cls.academy_id != admin.academy_id:
        raise _not_found("class")
    if not cls.is_active and class_id != current:
        raise ApiError(409, "class_inactive", "This class is deactivated. It gets no new fees.")


def _check_name_free(db: Session, admin: User, data: FeeIn, own_id: int | None = None) -> None:
    """Two active fees with one name for the same class (or both academy-wide) are a double charge waiting to happen."""
    query = select(FeeStructure.id).where(
        FeeStructure.academy_id == admin.academy_id, FeeStructure.is_active.is_(True),
        FeeStructure.class_id.is_(None) if data.class_id is None else FeeStructure.class_id == data.class_id,
        func.lower(FeeStructure.name) == func.lower(data.name))
    if own_id is not None:
        query = query.where(FeeStructure.id != own_id)
    if db.scalar(query.limit(1)) is not None:
        message = "There is already an active fee with this name here."
        raise ApiError(409, "fee_exists", message, fields={"name": message})


def create_fee(db: Session, admin: User, data: FeeIn) -> dict:
    _check_class(db, admin, data.class_id)
    _check_name_free(db, admin, data)
    fee = FeeStructure(academy_id=admin.academy_id, class_id=data.class_id, name=data.name, amount=data.amount,
                       billing_cycle=data.billing_cycle)
    db.add(fee)
    db.commit()
    return _fee_payload(fee, _class_name(db, fee.class_id))


def update_fee(db: Session, admin: User, fee_id: int, data: FeeIn) -> dict:
    """Name and amount may always change: issued invoices keep their own copy. Class and cycle are fixed once the fee
    has been invoiced, because the duplicate protection (NFR-7) and the transfer rule (13.3) read them."""
    fee = _fee(db, admin, fee_id)
    if not fee.is_active:
        raise ApiError(409, "fee_inactive", "This fee is deactivated and cannot be changed. Add a new one.")
    _check_class(db, admin, data.class_id, current=fee.class_id)
    changed = [field for field in ("class_id", "billing_cycle") if getattr(data, field) != getattr(fee, field)]
    if changed and db.scalar(select(Invoice.id).where(Invoice.fee_structure_id == fee.id).limit(1)) is not None:
        message = "Invoices were already issued for this fee. Deactivate it and add a new one."
        raise ApiError(409, "fee_in_use", message, fields={field: message for field in changed})
    _check_name_free(db, admin, data, own_id=fee.id)
    fee.name, fee.class_id, fee.amount, fee.billing_cycle = (
        data.name, data.class_id, data.amount, data.billing_cycle)
    db.commit()
    return _fee_payload(fee, _class_name(db, fee.class_id))


def deactivate_fee(db: Session, admin: User, fee_id: int) -> dict:
    """No new invoices from now on; issued ones stay. Repeating it changes nothing. There is no delete."""
    fee = _fee(db, admin, fee_id)
    fee.is_active = False
    db.commit()
    return _fee_payload(fee, _class_name(db, fee.class_id))


# --- invoices ---

def _invoice_query(admin: User):
    return (select(Invoice, User.full_name, Class.name)
            .join(User, User.id == Invoice.student_user_id)
            .join(FeeStructure, FeeStructure.id == Invoice.fee_structure_id)
            .outerjoin(Class, Class.id == FeeStructure.class_id)  # no class: academy-wide fee
            .where(Invoice.academy_id == admin.academy_id)
            .options(selectinload(Invoice.lines)))


def invoice_payload(invoice: Invoice, student_name: str, class_name: str | None, today: date) -> dict:
    """The invoice object of contract 13.4."""
    return {
        "id": invoice.id, "number": f"INV-{invoice.id:05d}",
        "student": {"id": invoice.student_user_id, "full_name": student_name},
        "class_name": class_name, "description": ", ".join(line.description for line in invoice.lines),
        "period_start": invoice.period_start.isoformat(), "period_end": invoice.period_end.isoformat(),
        "due_date": invoice.due_date.isoformat(), "currency": invoice.currency,
        "subtotal": str(money(invoice.subtotal)), "tax_rate": str(money(invoice.tax_rate)),
        "tax_amount": str(money(invoice.tax_amount)), "total": str(money(invoice.total)),
        "status": invoice_status(invoice.paid_at, invoice.due_date, today),
        "paid_at": iso(invoice.paid_at) if invoice.paid_at else None, "issued_at": iso(invoice.created_at)}


def list_invoices(db: Session, admin: User, today: date, status: str | None, student_user_id: int | None) -> dict:
    """Newest period first. The counts follow the student filter but not the status filter (screens 24 and 26).
    Everything is read and then filtered here: fine for the size of one academy now, no paging yet."""
    query = _invoice_query(admin)
    if student_user_id is not None:
        student = db.get(User, student_user_id)  # a deactivated student's invoices stay visible
        if student is None or student.academy_id != admin.academy_id or student.role != Role.STUDENT:
            raise _not_found("student")
        query = query.where(Invoice.student_user_id == student_user_id)
    rows = db.execute(query.order_by(Invoice.period_start.desc(), Invoice.id.desc())).all()
    invoices = [invoice_payload(invoice, student, cls, today) for invoice, student, cls in rows]
    counts = {name: 0 for name in INVOICE_STATUSES}
    for row in invoices:
        counts[row["status"]] += 1
    if status is not None:
        invoices = [row for row in invoices if row["status"] == status]
    return {"counts": counts, "invoices": invoices}


def get_invoice(db: Session, admin: User, invoice_id: int, today: date) -> dict:
    """Screen 25. `payments`: every attempt, newest first (S2-15), failed ones included."""
    row = db.execute(_invoice_query(admin).where(Invoice.id == invoice_id)).first()
    if row is None:
        raise _not_found("invoice")
    invoice, student, cls = row
    return {**invoice_payload(invoice, student, cls, today),
            "lines": [{"description": line.description, "amount": str(money(line.amount))} for line in invoice.lines],
            "payments": [_payment_row(p) for p in db.scalars(
                select(Payment).where(Payment.invoice_id == invoice.id).order_by(Payment.id.desc()))]}


def _payment_row(payment: Payment) -> dict:
    return {"id": payment.id, "date": iso(payment.created_at), "gateway": payment.gateway,
            "reference": payment.reference, "amount": str(money(payment.amount)), "currency": payment.currency,
            "result": payment.status, "failure_message": payment.failure_message,
            "completed_at": iso(payment.completed_at) if payment.completed_at else None}


def send_reminder(db: Session, admin: User, invoice_id: int, today: date, mailer: EmailService) -> dict:
    """Sends one email to the student and says whether it went out. Recorded as a notification (S2-19); no retry."""
    row = db.execute(_invoice_query(admin).where(Invoice.id == invoice_id)).first()
    if row is None:
        raise _not_found("invoice")
    invoice, student_name, _ = row
    if invoice.paid_at is not None:
        raise ApiError(409, "invoice_paid", "This invoice is already paid. No reminder is needed.")
    student = db.get(User, invoice.student_user_id)
    if not student.is_active:
        raise ApiError(409, "student_inactive", "This student is deactivated, so no reminder is sent.")
    academy = db.get(Academy, admin.academy_id)
    overdue = invoice_status(invoice.paid_at, invoice.due_date, today) == "overdue"
    outcome = deliver(
        db, mailer, academy_id=academy.id, user_id=student.id, event_type=EVENT_FEE_MANUAL,
        reference=f"invoice:{invoice.id}", once=False,
        build=lambda: invoice_reminder_email(
            student.email, student_name, academy.name, f"INV-{invoice.id:05d}", str(money(invoice.total)),
            invoice.currency, invoice.due_date.isoformat(), overdue, f"{frontend_url()}/login"))
    return {"email_sent": outcome == NOTIFY_SENT}
