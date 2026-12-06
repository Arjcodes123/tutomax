"""S2-19 remainders (contract 22): admin list, retry (button and automatic), report-ready, payment receipt."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.billing.generate import generate_invoices
from app.email.service import EmailService
from app.models import Academy, Notification, ParentChild, Role
from app.models.base_mixins import utcnow
from app.notifications.send import send_due
from test_auth_api import login
from test_billing_generate import Mail, add_fee, add_user, enroll, mail, w  # noqa: F401  (fixtures)
from test_notifications import TODAY, mark, parent_of, rows, run

URL = "/api/admin/notifications"


def as_(client, email="admin@mine.test"):
    client.post("/api/auth/logout")
    assert login(client, email).status_code == 200


def failed_absence(w, mail):
    parent_of(w)
    mark(w)
    mail.fail = True
    out = run(w, mail)
    mail.fail = False
    assert out.failed == 2
    return rows(w)


def age(w, row, minutes):
    row.last_attempt_at = utcnow() - timedelta(minutes=minutes)
    w["db"].commit()


# ---- the admin list
def test_the_list_shows_status_recipient_and_counts_for_this_academy_only(client, w, mail):
    parent_of(w)
    mark(w)
    run(w, mail)
    other = Academy(name="Other")
    w["db"].add(other)
    w["db"].commit()
    stranger = add_user(w["db"], other, "x@other.test", Role.STUDENT, name="Far")
    w["db"].add(Notification(academy_id=other.id, user_id=stranger.id, event_type="fee_overdue", reference="invoice:9",
                             status="failed"))
    w["db"].commit()
    as_(client)
    body = client.get(URL).json()
    assert body["total"] == 2 and body["counts"] == {"sent": 2, "failed": 0, "pending": 0}
    first = body["notifications"][0]
    assert first["event_type"] == "attendance_absent" and first["event_label"] == "Absence alert"
    assert first["channel"] == "email" and first["status"] == "sent" and first["attempts"] == 1
    assert {n["recipient"]["email"] for n in body["notifications"]} == {"zain@mine.test", "mum@mine.test"}
    assert first["created_at"].endswith("Z") and first["sent_at"].endswith("Z") and first["can_retry"] is False
    assert "x@other.test" not in str(body)
    assert {"value": "payment_receipt", "label": "Payment receipt"} in body["event_types"]


def test_filters_paging_and_bad_values(client, w, mail):
    failed_absence(w, mail)
    as_(client)
    assert client.get(URL + "?status=failed").json()["total"] == 2
    assert client.get(URL + "?status=sent").json()["notifications"] == []
    assert client.get(URL + "?event_type=fee_overdue").json()["total"] == 0
    assert client.get(URL + "?event_type=attendance_absent&limit=1").json()["notifications"][0]["can_retry"] is True
    assert len(client.get(URL + "?limit=1&offset=1").json()["notifications"]) == 1
    for bad in ("?status=done", "?limit=0", "?limit=500", "?offset=-1"):
        assert client.get(URL + bad).status_code == 422


@pytest.mark.parametrize("email", ["tutor@mine.test", "zain@mine.test"])
def test_only_the_admin_sees_notifications(client, w, mail, email):
    as_(client, email)
    assert client.get(URL).status_code == 403
    assert client.post(f"{URL}/1/retry").status_code == 403
    assert client.post(f"{URL}/report-ready", json={}).status_code == 403


def test_no_session_is_401(client, w):
    assert client.get(URL).status_code == 401


# ---- retry by hand
def test_retry_sends_a_failed_message_again_once(client, w, mail):
    failed = failed_absence(w, mail)
    assert {r.last_error for r in failed} == {"email_error"} and all(r.attempts == 1 for r in failed)
    as_(client)
    r = client.post(f"{URL}/{failed[0].id}/retry")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "sent" and body["attempts"] == 2 and body["last_error"] is None and body["can_retry"] is False
    assert body["sent_at"].endswith("Z") and len(mail.sent) == 1
    assert "marked absent in Class A" in mail.sent[0].body_text
    again = client.post(f"{URL}/{failed[0].id}/retry")
    assert again.status_code == 409 and again.json()["error"]["code"] == "not_retryable" and len(mail.sent) == 1


def test_a_retry_that_fails_again_stays_failed_and_counts(client, w, mail):
    failed = failed_absence(w, mail)
    mail.fail = True
    as_(client)
    body = client.post(f"{URL}/{failed[0].id}/retry").json()
    assert (body["status"], body["attempts"], body["last_error"], body["can_retry"]) == ("failed", 2, "email_error", True)


def test_retry_of_another_academy_or_unknown_id_is_404(client, w, mail):
    other = Academy(name="Other")
    w["db"].add(other)
    w["db"].commit()
    far = add_user(w["db"], other, "x@other.test", Role.STUDENT)
    row = Notification(academy_id=other.id, user_id=far.id, event_type="fee_overdue", reference="invoice:9",
                       status="failed", attempts=1)
    w["db"].add(row)
    w["db"].commit()
    as_(client)
    assert client.post(f"{URL}/{row.id}/retry").status_code == 404
    assert client.post(f"{URL}/99999/retry").status_code == 404
    assert client.post(f"{URL}/0/retry").status_code == 422


def test_a_sent_message_cannot_be_retried(client, w, mail):
    mark(w)
    run(w, mail)
    as_(client)
    r = client.post(f"{URL}/{rows(w)[0].id}/retry")
    assert r.status_code == 409 and r.json()["error"]["code"] == "not_retryable"


def test_retry_when_the_thing_is_gone_says_cannot_build_and_stays_failed(client, w, mail):
    add_fee(w["db"], w["academy"], w["a"], "1000")
    enroll(w["db"], w["a"], w["zain"])
    generate_invoices(w["db"], TODAY)
    mail.fail = True
    run(w, mail, today=TODAY + timedelta(days=30))
    mail.fail = False
    [row] = rows(w)
    assert row.status == "failed" and row.event_type == "fee_overdue"
    from app.models import Invoice
    for inv in w["db"].scalars(select(Invoice)):
        inv.paid_at = utcnow()
    w["db"].commit()
    as_(client)
    r = client.post(f"{URL}/{row.id}/retry")
    assert r.status_code == 409 and r.json()["error"]["code"] == "cannot_build"
    w["db"].refresh(row)
    assert (row.status, row.last_error, row.attempts) == ("failed", "cannot_build", 2) and mail.sent == []


def test_a_stuck_pending_row_can_be_retried_only_after_30_minutes(client, w, mail):
    parent_of(w)
    mark(w)
    run(w, mail)
    row = rows(w)[0]
    row.status = "pending"
    row.sent_at = None
    w["db"].commit()
    as_(client)
    age(w, row, 5)
    assert all(n["can_retry"] is False for n in client.get(URL).json()["notifications"] if n["id"] == row.id)
    assert client.post(f"{URL}/{row.id}/retry").status_code == 409
    age(w, row, 31)
    r = client.post(f"{URL}/{row.id}/retry")
    assert r.status_code == 200 and r.json()["status"] == "sent" and r.json()["attempts"] == 2


# ---- automatic retry in the send command
def test_the_command_retries_failed_rows_after_15_minutes_up_to_3_attempts(w, mail):
    failed = failed_absence(w, mail)
    out = run(w, mail)  # right away: nothing is old enough
    assert (out.retried, out.failed, mail.sent) == (0, 0, [])
    for row in failed:
        age(w, row, 16)
    mail.fail = True
    out = run(w, mail)
    assert (out.retried, out.failed) == (0, 2) and all(r.attempts == 2 for r in rows(w))
    for row in rows(w):
        age(w, row, 16)
    out = run(w, mail)
    assert (out.retried, out.failed) == (0, 2) and all(r.attempts == 3 for r in rows(w))
    for row in rows(w):
        age(w, row, 600)
    out = run(w, mail)  # third attempt was the last
    assert (out.retried, out.failed) == (0, 0) and all(r.attempts == 3 and r.status == "failed" for r in rows(w))


def test_the_command_retry_delivers_when_the_mail_service_is_back(w, mail):
    failed = failed_absence(w, mail)
    for row in failed:
        age(w, row, 20)
    out = run(w, mail)
    assert (out.retried, out.failed) == (2, 0) and len(mail.sent) == 2
    assert all(r.status == "sent" and r.attempts == 2 for r in rows(w))
    assert run(w, mail).retried == 0 and len(mail.sent) == 2


# ---- report ready
def test_report_ready_goes_once_per_month_to_each_academy_admin(w, mail):
    second = add_user(w["db"], w["academy"], "admin2@mine.test", Role.ACADEMY_ADMIN, name="Second Admin")
    out = run(w, mail, today=date(2026, 12, 2))
    assert out.report_sent == 2 and {m.to for m in mail.sent} == {"admin@mine.test", second.email}
    msg = mail.sent[0]
    assert msg.kind == "report_ready" and "reports for 2026-11" in msg.subject and "/admin/reports" in msg.body_text
    assert all(r.event_type == "report_ready" and r.reference == "report:2026-11" for r in rows(w))
    assert run(w, mail, today=date(2026, 12, 6)).report_sent == 0 and len(mail.sent) == 2  # same month
    assert run(w, mail, today=date(2026, 12, 20)).report_sent == 0 and len(mail.sent) == 2
    assert run(w, mail, today=date(2026, 12, 8), ).report_sent == 0  # too late in the month for a first run
    assert run(w, mail, today=date(2027, 1, 3)).report_sent == 2  # a new month, a new message
    assert "reports for 2026-12" in mail.sent[-1].subject


def test_the_manual_report_ready_mails_the_signed_in_admin_and_is_recorded(client, w, mail):
    as_(client)
    r = client.post(f"{URL}/report-ready", json={"report_type": "revenue", "start_date": "2026-11-01",
                                                  "end_date": "2026-11-30"})
    assert r.status_code == 201 and r.json()["email_sent"] is True
    [msg] = mail.sent
    assert msg.to == "admin@mine.test" and "revenue report, 2026-11-01 to 2026-11-30" in msg.subject
    assert msg.body_text.endswith("/admin/reports/revenue\n")
    client.post(f"{URL}/report-ready", json={"report_type": "revenue", "start_date": "2026-11-01", "end_date": "2026-11-30"})
    assert len(mail.sent) == 2 and [n.event_type for n in rows(w)] == ["report_ready_manual"] * 2
    assert client.get(URL + "?event_type=report_ready_manual").json()["total"] == 2


def test_the_manual_report_ready_reports_a_failed_email_and_can_be_retried(client, w, mail):
    as_(client)
    mail.fail = True
    r = client.post(f"{URL}/report-ready", json={"report_type": "attendance", "start_date": "2026-11-01",
                                                  "end_date": "2026-11-30"})
    assert r.status_code == 201 and r.json()["email_sent"] is False
    mail.fail = False
    assert client.post(f"{URL}/{r.json()['notification_id']}/retry").json()["status"] == "sent"
    assert "attendance report" in mail.sent[0].subject and mail.sent[0].body_text.endswith("/admin/reports/attendance\n")


@pytest.mark.parametrize("body", [
    {}, {"report_type": "grades", "start_date": "2026-11-01", "end_date": "2026-11-30"},
    {"report_type": "revenue", "start_date": "2026-11-30", "end_date": "2026-11-01"},
    {"report_type": "revenue", "start_date": "11/01/2026", "end_date": "2026-11-30"},
    {"report_type": "revenue", "start_date": "2026-11-01"}])
def test_report_ready_bad_bodies_are_422(client, w, mail, body):
    as_(client)
    assert client.post(f"{URL}/report-ready", json=body).status_code == 422 and mail.sent == []
