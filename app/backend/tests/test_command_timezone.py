"""S2-23: the invoice and notification commands, run without --date, use each academy's own calendar date."""
from datetime import date, timedelta

from sqlalchemy import select

from app.billing import generate
from app.billing.generate import generate_invoices
from app.models import Invoice
from app.notifications import send
from app.notifications.send import send_due
from app.email.service import EmailService
from test_billing_generate import add_fee, enroll, invoices, mail, w  # noqa: F401  (fixtures)
from test_notifications import mark


def test_generation_without_a_date_uses_the_academy_day(w, monkeypatch):
    db = w["db"]
    add_fee(db, w["academy"], w["a"], "1000")
    enroll(db, w["a"], w["zain"])
    seen = []

    def fake(academy):
        seen.append(academy.id)
        return date(2026, 12, 3)  # in the academy it is already December, whatever the server clock says

    monkeypatch.setattr(generate, "academy_today", fake)
    assert generate_invoices(db, None).created == 1
    assert seen == [w["academy"].id]
    assert invoices(db)[0].period_start == date(2026, 12, 1)
    # a given date still wins over the academy zone
    assert generate_invoices(db, date(2026, 11, 10)).created == 1
    assert sorted(i.period_start for i in invoices(db)) == [date(2026, 11, 1), date(2026, 12, 1)]


def test_notifications_without_a_date_use_the_academy_day(w, mail, monkeypatch):
    mark(w, day=date(2026, 11, 10))
    monkeypatch.setattr(send, "academy_today", lambda academy: date(2026, 11, 10))
    out = send_due(w["db"], None, EmailService(mail))
    assert out.absence_sent == 1 and len(mail.sent) == 1
    # the same data, but the academy's day is 9 days later: the absence is too old for an alert
    monkeypatch.setattr(send, "academy_today", lambda academy: date(2026, 11, 10) + timedelta(days=9))
    assert send_due(w["db"], None, EmailService(mail)).absence_sent == 0


def test_an_academy_that_is_suspended_is_skipped_without_a_date(w, mail):
    mark(w, day=date(2026, 11, 10))
    w["academy"].is_active = False
    w["db"].commit()
    assert send_due(w["db"], None, EmailService(mail)).absence_sent == 0
