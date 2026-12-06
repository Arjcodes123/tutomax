"""S2-19 (reduced scope, Product Owner Day 5): absence alerts and automatic fee reminders by email, with the delivery
status stored (contract 18). No retry, no admin view, no second channel."""
from datetime import date, time, timedelta

import pytest
from sqlalchemy import select

from app.models import Attendance, ClassSession, Notification, ParentChild, Role
from app.models.base_mixins import utcnow
from app.notifications import send
from app.notifications.delivery import deliver
from app.notifications.send import send_due
from app.email.service import EmailService
from test_auth_api import login
from test_billing_generate import Mail, add_fee, add_user, enroll, invoices, mail, w  # noqa: F401  (fixtures)
from app.billing.generate import generate_invoices

TODAY = date(2026, 11, 10)


def mark(w, day=TODAY, status="absent", student=None, session_status="scheduled", start=time(9, 0)):
    db, cls = w["db"], w["a"]
    student = student or w["zain"]
    enrollment = enroll(db, cls, student, start=date(2026, 9, 1) + timedelta(days=len(db.scalars(
        select(ClassSession)).all())))
    session = ClassSession(class_id=cls.id, session_date=day, start_time=start, end_time=time(23, 0),
                           status=session_status)
    db.add(session)
    db.commit()
    row = Attendance(session_id=session.id, student_user_id=student.id, enrollment_id=enrollment.id, status=status,
                     marked_by_user_id=w["tutor"].id)
    db.add(row)
    db.commit()
    return row


def parent_of(w, email="mum@mine.test", child=None, **changes):
    parent = add_user(w["db"], w["academy"], email, Role.PARENT, name="Sara Malik", **changes)
    w["db"].add(ParentChild(parent_user_id=parent.id, child_user_id=(child or w["zain"]).id))
    w["db"].commit()
    return parent


def run(w, mail, today=TODAY, academy_id=None):
    return send_due(w["db"], today, EmailService(mail), academy_id)


def rows(w):
    return w["db"].scalars(select(Notification).order_by(Notification.id)).all()


def test_an_absence_mails_the_student_and_the_linked_parent_once(w, mail):
    parent_of(w)
    mark(w)
    out = run(w, mail)
    assert (out.absence_sent, out.failed) == (2, 0)
    by_to = {m.to: m for m in mail.sent}
    assert set(by_to) == {"zain@mine.test", "mum@mine.test"}
    assert "You were marked absent in Class A on 2026-11-10 (class at 09:00)" in by_to["zain@mine.test"].body_text
    assert "Zain Malik was marked absent" in by_to["mum@mine.test"].body_text
    assert all(r.status == "sent" and r.sent_at and r.channel == "email" for r in rows(w))
    again = run(w, mail)
    assert (again.absence_sent, again.failed, len(mail.sent), len(rows(w))) == (0, 0, 2, 2)


@pytest.mark.parametrize("changes", [
    {"status": "present"}, {"session_status": "cancelled"}, {"day": TODAY - timedelta(days=8)},
    {"day": TODAY + timedelta(days=1)}])
def test_what_gets_no_alert(w, mail, changes):
    mark(w, **changes)
    assert run(w, mail).absence_sent == 0 and mail.sent == [] and rows(w) == []


def test_the_seventh_day_back_still_counts(w, mail):
    mark(w, day=TODAY - timedelta(days=7))
    assert run(w, mail).absence_sent == 1


def test_a_mark_corrected_before_the_run_sends_nothing_and_a_new_session_sends_again(w, mail):
    row = mark(w)
    row.status = "present"
    w["db"].commit()
    assert run(w, mail).absence_sent == 0
    row.status = "absent"
    w["db"].commit()
    assert run(w, mail).absence_sent == 1
    mark(w, start=time(14, 0))
    assert run(w, mail).absence_sent == 1


def test_inactive_people_and_suspended_academies(w, mail):
    parent_of(w, is_active=False)
    mark(w)
    assert run(w, mail).absence_sent == 1 and [m.to for m in mail.sent] == ["zain@mine.test"]
    other = add_user(w["db"], w["academy"], "gone@mine.test", is_active=False)
    parent_of(w, "dad@mine.test", child=other)
    mark(w, student=other, start=time(10, 0))
    assert run(w, mail).absence_sent == 0  # a deactivated student: nobody is mailed about them
    w["academy"].is_active = False
    mark(w, start=time(11, 0))
    assert run(w, mail).absence_sent == 0


def test_only_the_asked_academy(w, mail):
    mark(w)
    assert run(w, mail, academy_id=w["academy"].id + 1).absence_sent == 0
    assert run(w, mail, academy_id=w["academy"].id).absence_sent == 1


def invoice_due(w, due):
    add_fee(w["db"], w["academy"], w["a"])
    enroll(w["db"], w["a"], w["zain"])
    generate_invoices(w["db"], TODAY)
    invoice = invoices(w["db"])[0]
    invoice.due_date = due
    w["db"].commit()
    return invoice


@pytest.mark.parametrize("days, due_soon, overdue", [(4, 0, 0), (3, 1, 0), (0, 1, 0), (-1, 0, 1), (-60, 0, 1)])
def test_which_invoices_are_reminded(w, mail, days, due_soon, overdue):
    invoice_due(w, TODAY + timedelta(days=days))
    out = run(w, mail)
    assert (out.due_soon_sent, out.overdue_sent, len(mail.sent)) == (due_soon, overdue, due_soon + overdue)


def test_one_due_soon_then_one_overdue_to_student_and_parent(w, mail):
    parent_of(w)
    invoice = invoice_due(w, TODAY + timedelta(days=2))
    assert run(w, mail).due_soon_sent == 2
    assert run(w, mail, TODAY + timedelta(days=1)).due_soon_sent == 0
    assert run(w, mail, TODAY + timedelta(days=3)).overdue_sent == 2
    assert run(w, mail, TODAY + timedelta(days=20)).overdue_sent == 0
    assert len(mail.sent) == 4
    parent_mail = [m for m in mail.sent if m.to == "mum@mine.test"]
    assert f"Invoice INV-{invoice.id:05d} for Zain Malik from Mine Academy" in parent_mail[0].body_text
    assert "is due on" in parent_mail[0].body_text and "was due on" in parent_mail[1].body_text
    assert [r.event_type for r in rows(w)] == ["fee_due_soon"] * 2 + ["fee_overdue"] * 2


def test_a_paid_invoice_is_not_reminded(w, mail):
    invoice = invoice_due(w, TODAY - timedelta(days=1))
    invoice.paid_at = utcnow()
    w["db"].commit()
    assert run(w, mail).overdue_sent == 0 and mail.sent == []


def test_a_failed_email_is_recorded_and_not_retried(w, mail):
    parent_of(w)
    mark(w)
    mail.fail = True
    out = run(w, mail)
    assert (out.absence_sent, out.failed) == (0, 2)
    assert [(r.status, r.sent_at) for r in rows(w)] == [("failed", None)] * 2
    mail.fail = False
    again = run(w, mail)
    assert (again.absence_sent, again.failed, mail.sent) == (0, 0, [])


def test_a_claim_made_by_another_run_is_not_sent_again(w, mail):
    args = dict(academy_id=w["academy"].id, user_id=w["zain"].id, event_type="fee_overdue", reference="invoice:1")
    w["db"].add(Notification(once_key="invoice:1", **args))  # left `pending` by a run that stopped in the middle
    w["db"].commit()
    assert deliver(w["db"], EmailService(mail), build=lambda: pytest.fail("must not be built"), **args) is None


def test_the_admin_button_is_recorded_each_time(w, mail, client):
    invoice = invoice_due(w, TODAY + timedelta(days=2))
    login(client, "admin@mine.test")
    url = f"/api/admin/invoices/{invoice.id}/reminder"
    assert client.post(url).json() == {"email_sent": True}
    mail.fail = True
    assert client.post(url).json() == {"email_sent": False}
    assert [(r.event_type, r.status, r.once_key) for r in rows(w)] == [
        ("fee_reminder_manual", "sent", None), ("fee_reminder_manual", "failed", None)]
    mail.fail = False
    assert run(w, mail).due_soon_sent == 1  # the button does not use up the automatic reminder


def test_command(w, mail, monkeypatch, capsys):
    mark(w)
    from app.db import session as db_session
    from sqlalchemy.orm import sessionmaker
    engine = w["db"].get_bind()
    monkeypatch.setattr(db_session, "engine", engine)
    monkeypatch.setattr(db_session, "SessionLocal", sessionmaker(bind=engine, autoflush=False, expire_on_commit=False))
    assert send.main(["--date", "not-a-date"]) == 1
    assert send.main(["--date", "2026-11-10"]) == 0
    assert "absence alerts 1, due-soon reminders 0, overdue reminders 0, report-ready 0, retried 0, failed 0" in capsys.readouterr().out
    mail.fail = True
    mark(w, start=time(15, 0))
    assert send.main(["--date", "2026-11-10"]) == 2
