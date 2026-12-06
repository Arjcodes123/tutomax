"""Automatic attendance alerts and fee reminders by email (S2-19, FR-6.1, 6.2, contract 18). Owner: Javeria.

    python -m app.notifications.send [--date YYYY-MM-DD] [--academy ID]      (from app/backend)

Like invoice generation this is a function plus a command: something outside (cron, a task) runs it. It is safe to run
as often as wanted: each message goes once per person. A command and not a call inside the attendance submit, so a
tutor never waits for the mail provider and has until the next run to correct a wrong mark.
Exit code: 0 all fine, 1 bad date or out-of-date database, 2 at least one email could not be sent.
"""
import argparse
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from functools import partial

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.billing.calc import money
from app.core.timezone import academy_today
from app.email.service import EmailService, get_email_service
from app.email.templates import attendance_alert_email, invoice_reminder_email, report_ready_email
from app.invites.security import as_utc
from app.invites.service import frontend_url
from app.models import Academy, Attendance, Class, ClassSession, Invoice, Notification, ParentChild, Role, User
from app.models.base_mixins import utcnow
from app.models.notifications import (EVENT_ABSENCE, EVENT_FEE_DUE_SOON, EVENT_FEE_OVERDUE, EVENT_REPORT_READY,
                                      NOTIFY_FAILED, NOTIFY_PENDING, NOTIFY_SENT)
from app.models.teacher_models import SESSION_SCHEDULED
from app.notifications.delivery import MAX_ATTEMPTS, RETRY_AFTER_MINUTES, STUCK_PENDING_MINUTES, deliver, retry
from app.notifications.messages import build_message

DUE_SOON_DAYS = 3  # "due soon": due today or within this many days
REPORT_READY_DAYS = 7  # the report-ready message goes out on the 1st to this day of the month
ABSENCE_DAYS = 7  # an absence older than this gets no alert (a first run must not mail months of history)


@dataclass
class SendResult:
    absence_sent: int = 0
    due_soon_sent: int = 0
    overdue_sent: int = 0
    report_sent: int = 0
    retried: int = 0  # automatic retries that went out
    failed: int = 0  # sends and retries that did not go out in this run

    def count(self, outcome: str | None, field: str) -> None:
        if outcome == NOTIFY_SENT:
            setattr(self, field, getattr(self, field) + 1)
        elif outcome is not None:
            self.failed += 1

    def __str__(self) -> str:
        return (f"absence alerts {self.absence_sent}, due-soon reminders {self.due_soon_sent}, "
                f"overdue reminders {self.overdue_sent}, report-ready {self.report_sent}, retried {self.retried}, "
                f"failed {self.failed}")


def recipients(db: Session, academy_id: int, student: User) -> list[User]:
    """The student and the active linked parents of the same academy (`parent_children`)."""
    parents = db.scalars(select(User).join(ParentChild, ParentChild.parent_user_id == User.id).where(
        ParentChild.child_user_id == student.id, User.academy_id == academy_id, User.role == Role.PARENT,
        User.is_active.is_(True)).order_by(User.id))
    return [student, *parents]


def send_absence_alerts(db: Session, today: date, mailer: EmailService, out: SendResult,
                        academy_id: int | None = None) -> None:
    """Every current `absent` mark of a scheduled session of the last ABSENCE_DAYS days (today included)."""
    query = (select(Academy, ClassSession, Class.name, User)
             .select_from(Attendance)
             .join(ClassSession, ClassSession.id == Attendance.session_id)
             .join(Class, Class.id == ClassSession.class_id)
             .join(Academy, Academy.id == Class.academy_id)
             .join(User, User.id == Attendance.student_user_id)
             .where(Attendance.status == "absent", ClassSession.status == SESSION_SCHEDULED,
                    ClassSession.session_date <= today,
                    ClassSession.session_date >= today - timedelta(days=ABSENCE_DAYS),
                    Academy.is_active.is_(True), User.is_active.is_(True), User.academy_id == Class.academy_id)
             .order_by(ClassSession.session_date, ClassSession.start_time, Attendance.id))
    if academy_id is not None:
        query = query.where(Academy.id == academy_id)
    link = f"{frontend_url()}/login"
    for academy, session, class_name, student in db.execute(query).all():
        for person in recipients(db, academy.id, student):
            build = partial(attendance_alert_email, person.email, person.full_name, academy.name, class_name,
                            session.session_date.isoformat(), f"{session.start_time:%H:%M}", link,
                            student_name=None if person.id == student.id else student.full_name)
            out.count(deliver(db, mailer, academy_id=academy.id, user_id=person.id, event_type=EVENT_ABSENCE,
                              reference=f"session:{session.id}:student:{student.id}", build=build), "absence_sent")


def send_fee_reminders(db: Session, today: date, mailer: EmailService, out: SendResult,
                       academy_id: int | None = None) -> None:
    """UC-7: an unpaid invoice that is due within DUE_SOON_DAYS gets one reminder, an overdue one gets one more."""
    query = (select(Academy, Invoice, User)
             .select_from(Invoice)
             .join(Academy, Academy.id == Invoice.academy_id)
             .join(User, User.id == Invoice.student_user_id)
             .where(Invoice.paid_at.is_(None), Invoice.due_date <= today + timedelta(days=DUE_SOON_DAYS),
                    Academy.is_active.is_(True), User.is_active.is_(True))
             .order_by(Invoice.due_date, Invoice.id))
    if academy_id is not None:
        query = query.where(Academy.id == academy_id)
    link = f"{frontend_url()}/login"
    for academy, invoice, student in db.execute(query).all():
        overdue = today > invoice.due_date
        event, field = (EVENT_FEE_OVERDUE, "overdue_sent") if overdue else (EVENT_FEE_DUE_SOON, "due_soon_sent")
        for person in recipients(db, academy.id, student):
            build = partial(invoice_reminder_email, person.email, person.full_name, academy.name,
                            f"INV-{invoice.id:05d}", str(money(invoice.total)), invoice.currency,
                            invoice.due_date.isoformat(), overdue, link,
                            student_name=None if person.id == student.id else student.full_name)
            out.count(deliver(db, mailer, academy_id=academy.id, user_id=person.id, event_type=event,
                              reference=f"invoice:{invoice.id}", build=build), field)


def send_report_ready(db: Session, today: date, mailer: EmailService, out: SendResult,
                      academy_id: int | None = None) -> None:
    """FR-6.3: on the 1st to the 7th of a month the Academy Admins hear once that last month's reports can be opened
    (a run later in the month sends nothing, so a first run never mails an old month)."""
    if today.day > REPORT_READY_DAYS:
        return
    last_month = (today.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    query = select(Academy).where(Academy.is_active.is_(True)).order_by(Academy.id)
    if academy_id is not None:
        query = query.where(Academy.id == academy_id)
    link = f"{frontend_url()}/admin/reports"
    for academy in db.scalars(query).all():
        admins = db.scalars(select(User).where(User.academy_id == academy.id, User.role == Role.ACADEMY_ADMIN,
                                               User.is_active.is_(True), User.email_verified.is_(True))
                            .order_by(User.id)).all()
        for admin in admins:
            build = partial(report_ready_email, admin.email, admin.full_name, academy.name,
                            f"reports for {last_month}", link)
            out.count(deliver(db, mailer, academy_id=academy.id, user_id=admin.id, event_type=EVENT_REPORT_READY,
                              reference=f"report:{last_month}", build=build), "report_sent")


def retry_failed(db: Session, today: date, mailer: EmailService, out: SendResult,
                 academy_id: int | None = None) -> None:
    """NFR-6: a failed (or interrupted) notification is tried again after RETRY_AFTER_MINUTES, MAX_ATTEMPTS in all."""
    now = utcnow()
    query = (select(Notification).where(
        Notification.status.in_([NOTIFY_FAILED, NOTIFY_PENDING]), Notification.attempts < MAX_ATTEMPTS)
        .order_by(Notification.id))
    if academy_id is not None:
        query = query.where(Notification.academy_id == academy_id)
    for row in db.scalars(query).all():
        last = as_utc(row.last_attempt_at or row.created_at)
        wait = STUCK_PENDING_MINUTES if row.status == NOTIFY_PENDING else RETRY_AFTER_MINUTES
        if last > now - timedelta(minutes=wait):
            continue
        outcome = retry(db, mailer, row, lambda row=row: build_message(db, row, today))
        if outcome == NOTIFY_SENT:
            out.retried += 1
        elif outcome is not None:
            out.failed += 1


def send_due(db: Session, today: date | None, mailer: EmailService, academy_id: int | None = None) -> SendResult:
    """`today` None (the command without --date): each active academy is handled on its own calendar date (S2-23)."""
    out = SendResult()
    if today is None:
        query = select(Academy).where(Academy.is_active.is_(True)).order_by(Academy.id)
        if academy_id is not None:
            query = query.where(Academy.id == academy_id)
        for academy in db.scalars(query).all():
            day = academy_today(academy)
            retry_failed(db, day, mailer, out, academy.id)
            send_absence_alerts(db, day, mailer, out, academy.id)
            send_fee_reminders(db, day, mailer, out, academy.id)
            send_report_ready(db, day, mailer, out, academy.id)
        return out
    retry_failed(db, today, mailer, out, academy_id)  # first: what failed earlier is not counted again below
    send_absence_alerts(db, today, mailer, out, academy_id)
    send_fee_reminders(db, today, mailer, out, academy_id)
    send_report_ready(db, today, mailer, out, academy_id)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.notifications.send",
                                     description="Send the absence alerts and fee reminders that are due.")
    parser.add_argument("--date", help="run as if today were this day (YYYY-MM-DD)")
    parser.add_argument("--academy", type=int, help="only this academy id")
    args = parser.parse_args(argv)
    try:
        today = date.fromisoformat(args.date) if args.date else None  # None: each academy's own today
    except ValueError:
        print("--date must look like 2026-12-01.", file=sys.stderr)
        return 1

    from app.db import session as db_session
    from app.db.devdb import fix_hint, schema_problems
    problems = schema_problems(db_session.engine)
    if problems:
        print("The database is out of date (" + "; ".join(problems) + "). " + fix_hint(db_session.engine), file=sys.stderr)
        return 1
    with db_session.SessionLocal() as db:
        result = send_due(db, today, get_email_service(), args.academy)
    print(f"Notifications for {today or 'the current day of each academy'}: {result}")
    return 2 if result.failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
