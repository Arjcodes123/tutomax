"""Rebuild the email of a stored notification (S2-19 retry). A row stores no address or text, only the user and what the
message was about (`reference`), so the text is made again from today's data. Owner: Javeria."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.billing.calc import money
from app.email.base import EmailMessage
from app.email.templates import attendance_alert_email, invoice_reminder_email, report_ready_email, payment_receipt_email
from app.invites.service import frontend_url
from app.models import Academy, Attendance, Class, ClassSession, Invoice, Notification, Payment, User
from app.models.notifications import (EVENT_ABSENCE, EVENT_FEE_DUE_SOON, EVENT_FEE_MANUAL, EVENT_FEE_OVERDUE,
                                      EVENT_PAYMENT_RECEIPT, EVENT_REPORT_MANUAL, EVENT_REPORT_READY)

EVENT_LABELS = {
    EVENT_ABSENCE: "Absence alert",
    EVENT_FEE_DUE_SOON: "Fee due soon",
    EVENT_FEE_OVERDUE: "Fee overdue",
    EVENT_FEE_MANUAL: "Fee reminder (button)",
    EVENT_PAYMENT_RECEIPT: "Payment receipt",
    EVENT_REPORT_READY: "Report ready",
    EVENT_REPORT_MANUAL: "Report link (button)",
}


def build_receipt(db: Session, payment: Payment) -> EmailMessage:
    """The receipt text for a succeeded payment (also used by the retry)."""
    invoice = db.get(Invoice, payment.invoice_id)
    payer = db.get(User, payment.payer_user_id)
    student = db.get(User, invoice.student_user_id)
    academy = db.get(Academy, invoice.academy_id)
    paid_on = (payment.completed_at or invoice.paid_at).date().isoformat()
    return payment_receipt_email(payer.email, payer.full_name, academy.name, f"INV-{invoice.id:05d}",
                                 str(money(payment.amount)), payment.currency, paid_on, payment.reference,
                                 f"{frontend_url()}/home/fees", student_name=None if payer.id == student.id else student.full_name)


def build_message(db: Session, row: Notification, today: date | None = None) -> EmailMessage | None:
    """The message again, or None when the thing it was about is gone (invoice paid, mark corrected, user removed)."""
    today = today or date.today()
    person = db.get(User, row.user_id)
    academy = db.get(Academy, row.academy_id)
    if person is None or academy is None or not person.is_active:
        return None
    parts = row.reference.split(":")
    link = f"{frontend_url()}/login"
    if row.event_type == EVENT_ABSENCE and len(parts) == 4 and parts[0] == "session":
        found = db.execute(
            select(ClassSession, Class.name, Attendance.status).join(Class, Class.id == ClassSession.class_id)
            .join(Attendance, Attendance.session_id == ClassSession.id)
            .where(ClassSession.id == int(parts[1]), Attendance.student_user_id == int(parts[3]),
                   Class.academy_id == row.academy_id)).first()
        student = db.get(User, int(parts[3]))
        if found is None or student is None or found[2] != "absent":
            return None
        session, class_name, _ = found
        return attendance_alert_email(person.email, person.full_name, academy.name, class_name,
                                      session.session_date.isoformat(), f"{session.start_time:%H:%M}", link,
                                      student_name=None if person.id == student.id else student.full_name)
    if row.event_type in (EVENT_FEE_DUE_SOON, EVENT_FEE_OVERDUE, EVENT_FEE_MANUAL) and len(parts) == 2 \
            and parts[0] == "invoice":
        invoice = db.get(Invoice, int(parts[1]))
        if invoice is None or invoice.academy_id != row.academy_id or invoice.paid_at is not None:
            return None
        student = db.get(User, invoice.student_user_id)
        return invoice_reminder_email(person.email, person.full_name, academy.name, f"INV-{invoice.id:05d}",
                                      str(money(invoice.total)), invoice.currency, invoice.due_date.isoformat(),
                                      today > invoice.due_date, link,
                                      student_name=None if person.id == student.id else student.full_name)
    if row.event_type == EVENT_PAYMENT_RECEIPT and len(parts) == 2 and parts[0] == "payment":
        payment = db.get(Payment, int(parts[1]))
        if payment is None or payment.status != "succeeded" or payment.payer_user_id != person.id:
            return None
        return build_receipt(db, payment)
    if row.event_type == EVENT_REPORT_READY and len(parts) == 2 and parts[0] == "report":
        return report_ready_email(person.email, person.full_name, academy.name, f"reports for {parts[1]}",
                                  f"{frontend_url()}/admin/reports")
    if row.event_type == EVENT_REPORT_MANUAL and len(parts) == 4 and parts[0] == "report":
        return report_ready_email(person.email, person.full_name, academy.name,
                                  f"{parts[1]} report, {parts[2]} to {parts[3]}",
                                  f"{frontend_url()}/admin/reports/{parts[1]}")
    return None
