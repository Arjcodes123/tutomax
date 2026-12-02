"""S2-14: invoice generation and the reminder (contract 13.3 and 13.4, FR-4.1, 4.2, NFR-7)."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.billing import generate
from app.billing.generate import generate_invoices, period_for
from app.email.base import EmailBackend, EmailError
from app.email.service import EmailService, set_email_service
from app.models import Academy, Class, Enrollment, FeeStructure, Invoice, Role
from app.models.base_mixins import utcnow
from test_auth_api import login, make_user

TODAY = date(2026, 11, 10)  # in November, the fourth quarter
NEXT_MONTH = date(2026, 12, 3)


class Mail(EmailBackend):
    def __init__(self):
        self.sent, self.fail = [], False

    def send(self, message):
        if self.fail:
            raise EmailError("down")
        self.sent.append(message)
        return message.id


@pytest.fixture()
def mail():
    backend = Mail()
    set_email_service(EmailService(backend))
    yield backend
    set_email_service(None)


def add_user(db, academy, email, role=Role.STUDENT, name="Zain Malik", **changes):
    user = make_user(db, email=email, role=role)
    user.academy_id, user.full_name = academy.id, name
    for key, value in changes.items():
        setattr(user, key, value)
    db.commit()
    return user


def add_class(db, academy, tutor, code, **changes):
    cls = Class(academy_id=academy.id, tutor_user_id=tutor.id, name=f"Class {code}", subject="Maths", code=code,
                start_date=date(2026, 9, 1), **changes)
    db.add(cls)
    db.commit()
    return cls


def add_fee(db, academy, cls=None, amount="1000", cycle="monthly", name="Tuition", **changes):
    fee = FeeStructure(academy_id=academy.id, class_id=cls.id if cls else None, name=name, amount=Decimal(amount),
                       billing_cycle=cycle, **changes)
    db.add(fee)
    db.commit()
    return fee


def enroll(db, cls, student, start=date(2026, 9, 1), end=None, transferred_from=None):
    row = Enrollment(class_id=cls.id, student_user_id=student.id, start_date=start, end_date=end,
                     transferred_from_id=transferred_from.id if transferred_from else None)
    db.add(row)
    db.commit()
    return row


@pytest.fixture()
def w(db_session):
    academy = Academy(name="Mine Academy", currency="PKR", tax_rate=Decimal("16.50"))
    db_session.add(academy)
    db_session.commit()
    admin = add_user(db_session, academy, "admin@mine.test", Role.ACADEMY_ADMIN, name="Admin")
    tutor = add_user(db_session, academy, "tutor@mine.test", Role.TUTOR, name="Tutor")
    return {"db": db_session, "academy": academy, "admin": admin, "tutor": tutor,
            "a": add_class(db_session, academy, tutor, "A"), "b": add_class(db_session, academy, tutor, "B"),
            "zain": add_user(db_session, academy, "zain@mine.test")}


def invoices(db):
    return db.scalars(select(Invoice).order_by(Invoice.id)).all()


# --- periods ---

@pytest.mark.parametrize("cycle,day,expected", [
    ("monthly", date(2026, 11, 10), (date(2026, 11, 1), date(2026, 11, 30))),
    ("monthly", date(2028, 2, 29), (date(2028, 2, 1), date(2028, 2, 29))),
    ("monthly", date(2026, 12, 31), (date(2026, 12, 1), date(2026, 12, 31))),
    ("quarterly", date(2026, 1, 1), (date(2026, 1, 1), date(2026, 3, 31))),
    ("quarterly", date(2026, 5, 31), (date(2026, 4, 1), date(2026, 6, 30))),
    ("quarterly", date(2026, 11, 10), (date(2026, 10, 1), date(2026, 12, 31))),
    ("quarterly", date(2026, 12, 31), (date(2026, 10, 1), date(2026, 12, 31)))])
def test_periods(cycle, day, expected):
    assert period_for(cycle, day) == expected


# --- the basics ---

def test_class_fee_creates_one_invoice_with_the_academys_tax_and_a_second_run_changes_nothing(w):
    db = w["db"]
    fee = add_fee(db, w["academy"], w["a"], "4500.50", name="Maths fee")
    enrollment = enroll(db, w["a"], w["zain"])
    result = generate_invoices(db, TODAY)
    assert (result.created, result.already_issued, result.fees) == (1, 0, 1)
    [inv] = invoices(db)
    assert (inv.student_user_id, inv.fee_structure_id, inv.enrollment_id) == (w["zain"].id, fee.id, enrollment.id)
    assert (inv.period_start, inv.period_end, inv.due_date) == (date(2026, 11, 1), date(2026, 11, 30),
                                                                 TODAY + timedelta(days=14))
    assert (inv.currency, inv.tax_rate, inv.subtotal, inv.tax_amount, inv.total) == (
        "PKR", Decimal("16.50"), Decimal("4500.50"), Decimal("742.58"), Decimal("5243.08"))
    assert [(line.description, line.amount) for line in inv.lines] == [("Maths fee, Nov 2026", Decimal("4500.50"))]
    assert inv.paid_at is None
    again = generate_invoices(db, TODAY)
    assert (again.created, again.already_issued) == (0, 1) and len(invoices(db)) == 1
    later = generate_invoices(db, date(2026, 11, 30))  # the same period on another day: still nothing new
    assert later.created == 0 and len(invoices(db)) == 1


def test_next_period_gets_its_own_invoice_and_quarterly_is_labelled(w):
    db = w["db"]
    add_fee(db, w["academy"], w["a"], "1000")
    add_fee(db, w["academy"], w["a"], "2500", cycle="quarterly", name="Exam fee")
    enroll(db, w["a"], w["zain"])
    assert generate_invoices(db, TODAY).created == 2
    assert generate_invoices(db, NEXT_MONTH).created == 1  # December: the monthly one only
    assert generate_invoices(db, date(2027, 1, 5)).created == 2
    labels = sorted(inv.lines[0].description for inv in invoices(db))
    assert labels == sorted(["Exam fee, Q4 2026", "Exam fee, Q1 2027", "Tuition, Dec 2026", "Tuition, Jan 2027",
                             "Tuition, Nov 2026"])


def test_academy_wide_fee_is_charged_once_per_student_however_many_classes(w):
    db = w["db"]
    add_fee(db, w["academy"], None, "300", name="Registration")
    first = enroll(db, w["b"], w["zain"], start=date(2026, 10, 1))
    enroll(db, w["a"], w["zain"], start=date(2026, 11, 5))
    assert generate_invoices(db, TODAY).created == 1
    [inv] = invoices(db)
    assert inv.enrollment_id == first.id  # the earliest enrollment in the period
    assert generate_invoices(db, TODAY).created == 0 and len(invoices(db)) == 1


@pytest.mark.parametrize("start,end,billed", [
    (date(2026, 9, 1), date(2026, 10, 31), False),   # ended the day before the period
    (date(2026, 9, 1), date(2026, 11, 1), True),     # ends on its first day: any day counts, no part periods
    (date(2026, 11, 30), None, True),                # starts on its last day
    (date(2026, 12, 1), None, False),                # starts the day after
    (date(2026, 11, 20), date(2026, 11, 25), True)])  # inside it
def test_any_day_of_the_period_counts(w, start, end, billed):
    db = w["db"]
    add_fee(db, w["academy"], w["a"])
    enroll(db, w["a"], w["zain"], start=start, end=end)
    assert generate_invoices(db, TODAY).created == (1 if billed else 0)


def test_one_invoice_even_with_two_enrollments_in_the_class(w):
    db = w["db"]
    add_fee(db, w["academy"], w["a"])
    enroll(db, w["a"], w["zain"], start=date(2026, 9, 1), end=date(2026, 11, 3))
    enroll(db, w["a"], w["zain"], start=date(2026, 11, 8))
    assert generate_invoices(db, TODAY).created == 1


def test_nothing_for_inactive_fee_class_student_or_academy_and_other_roles(w):
    db = w["db"]
    off_fee = add_fee(db, w["academy"], w["a"], name="Off", is_active=False)
    dead_class = add_class(db, w["academy"], w["tutor"], "DEAD", is_active=False)
    add_fee(db, w["academy"], dead_class, name="Dead class fee")
    gone = add_user(db, w["academy"], "gone@mine.test", is_active=False)
    parent = add_user(db, w["academy"], "p@mine.test", Role.PARENT)
    enroll(db, w["a"], w["zain"])
    enroll(db, dead_class, w["zain"])
    enroll(db, w["b"], gone)
    add_fee(db, w["academy"], w["b"], name="B fee")
    enroll(db, w["b"], parent)  # not a student
    result = generate_invoices(db, TODAY)
    assert result.created == 0 and result.fees == 1 and invoices(db) == []  # only "B fee" is looked at: no valid student
    assert off_fee.is_active is False


def test_suspended_academy_gets_nothing_and_academies_do_not_mix(w):
    db = w["db"]
    other = Academy(name="Other Academy", currency="USD", tax_rate=Decimal("0"))
    db.add(other)
    db.commit()
    o_tutor = add_user(db, other, "tutor@other.test", Role.TUTOR)
    o_class = add_class(db, other, o_tutor, "OA")
    o_student = add_user(db, other, "s@other.test")
    add_fee(db, other, o_class, "50")
    enroll(db, o_class, o_student)
    add_fee(db, w["academy"], w["a"], "1000")
    enroll(db, w["a"], w["zain"])
    other.is_active = False
    db.commit()
    assert generate_invoices(db, TODAY).created == 1
    other.is_active = True
    db.commit()
    assert generate_invoices(db, TODAY, academy_id=other.id).created == 1
    by_student = {inv.student_user_id: inv for inv in invoices(db)}
    assert by_student[o_student.id].currency == "USD" and by_student[o_student.id].total == Decimal("50.00")
    assert by_student[w["zain"].id].total == Decimal("1165.00")
    # a class fee does not reach a student of another class
    assert db.scalar(select(func.count()).select_from(Invoice)) == 2


def test_a_lost_race_is_skipped_not_an_error(w, monkeypatch):
    db = w["db"]
    fee = add_fee(db, w["academy"], w["a"])
    enroll(db, w["a"], w["zain"])
    assert generate_invoices(db, TODAY).created == 1
    monkeypatch.setattr(generate, "_invoiced", lambda *args: False)  # the other run had not committed when we looked
    result = generate_invoices(db, TODAY)
    assert (result.created, result.already_issued) == (0, 1)
    assert len(invoices(db)) == 1 and invoices(db)[0].fee_structure_id == fee.id
    # the session still works after the rolled back savepoint
    assert db.scalar(select(func.count()).select_from(Invoice)) == 1


# --- transfer (PO decision 3) ---

def transferred(db, w, old_end=date(2026, 11, 7), new_start=date(2026, 11, 8)):
    old = enroll(db, w["a"], w["zain"], end=old_end)
    new = enroll(db, w["b"], w["zain"], start=new_start, transferred_from=old)
    return old, new


def test_transfer_old_fee_covers_the_period_of_the_move_and_the_new_one_starts_next_period(w):
    db = w["db"]
    fee_a = add_fee(db, w["academy"], w["a"], "1000", name="A fee")
    fee_b = add_fee(db, w["academy"], w["b"], "2000", name="B fee")
    transferred(db, w)
    result = generate_invoices(db, TODAY)
    assert (result.created, result.skipped_transfer) == (1, 1)
    assert [i.fee_structure_id for i in invoices(db)] == [fee_a.id]
    december = generate_invoices(db, NEXT_MONTH)  # A has ended, B starts
    assert december.created == 1 and invoices(db)[-1].fee_structure_id == fee_b.id


def test_transfer_result_does_not_depend_on_when_generation_runs(w):
    db = w["db"]
    fee_a = add_fee(db, w["academy"], w["a"], "1000", name="A fee")
    add_fee(db, w["academy"], w["b"], "2000", name="B fee")
    old = enroll(db, w["a"], w["zain"])
    assert generate_invoices(db, TODAY).created == 1  # before the move: A is invoiced
    old.end_date = date(2026, 11, 7)
    enroll(db, w["b"], w["zain"], start=date(2026, 11, 8), transferred_from=old)
    again = generate_invoices(db, TODAY)  # after the move
    assert (again.created, again.skipped_transfer) == (0, 1)
    assert [i.fee_structure_id for i in invoices(db)] == [fee_a.id]
    # the old fee is deactivated afterwards: it was invoiced, so it still covers the period
    fee_a.is_active = False
    db.commit()
    assert generate_invoices(db, TODAY).created == 0


def test_transfer_new_fee_is_charged_when_the_old_class_has_no_fee_of_that_cycle(w):
    db = w["db"]
    add_fee(db, w["academy"], w["a"], "1000", cycle="quarterly", name="A quarterly")
    fee_b = add_fee(db, w["academy"], w["b"], "2000", name="B monthly")
    transferred(db, w)
    result = generate_invoices(db, TODAY)  # different cycles: both are charged (known limit)
    assert result.created == 2 and result.skipped_transfer == 0
    assert fee_b.id in [i.fee_structure_id for i in invoices(db)]


def test_transfer_old_class_without_any_fee_charges_the_new_one(w):
    db = w["db"]
    fee_b = add_fee(db, w["academy"], w["b"], "2000")
    transferred(db, w)
    assert generate_invoices(db, TODAY).created == 1
    assert invoices(db)[0].fee_structure_id == fee_b.id


def test_transfer_that_happened_before_the_period_is_charged_normally(w):
    db = w["db"]
    add_fee(db, w["academy"], w["a"], "1000", name="A fee")
    fee_b = add_fee(db, w["academy"], w["b"], "2000", name="B fee")
    transferred(db, w, old_end=date(2026, 10, 20), new_start=date(2026, 10, 21))
    assert generate_invoices(db, TODAY).created == 1
    assert invoices(db)[0].fee_structure_id == fee_b.id


def test_transfer_chain_of_two_moves_and_an_academy_wide_fee_is_not_affected(w):
    db = w["db"]
    third = add_class(db, w["academy"], w["tutor"], "C")
    fee_a = add_fee(db, w["academy"], w["a"], "1000", name="A fee")
    add_fee(db, w["academy"], w["b"], "2000", name="B fee")
    add_fee(db, w["academy"], third, "3000", name="C fee")
    wide = add_fee(db, w["academy"], None, "100", name="Registration")
    first = enroll(db, w["a"], w["zain"], end=date(2026, 11, 2))
    second = enroll(db, w["b"], w["zain"], start=date(2026, 11, 3), end=date(2026, 11, 6), transferred_from=first)
    enroll(db, third, w["zain"], start=date(2026, 11, 7), transferred_from=second)
    result = generate_invoices(db, TODAY)
    assert result.skipped_transfer == 2  # B and C are covered by A's fee
    assert sorted(i.fee_structure_id for i in invoices(db)) == sorted([fee_a.id, wide.id])


# --- replaced fee (PO, Day 3) ---

def test_replacement_fee_starts_with_the_next_period(w):
    db = w["db"]
    old = add_fee(db, w["academy"], w["a"], "1000", name="Old")
    enroll(db, w["a"], w["zain"])
    assert generate_invoices(db, TODAY).created == 1
    old.is_active = False
    new = add_fee(db, w["academy"], w["a"], "1200", name="New")
    result = generate_invoices(db, TODAY)
    assert (result.created, result.skipped_replaced) == (0, 1)
    december = generate_invoices(db, NEXT_MONTH)
    assert december.created == 1 and invoices(db)[-1].fee_structure_id == new.id


def test_replacement_of_an_academy_wide_fee_and_only_the_same_cycle_and_class(w):
    db = w["db"]
    old = add_fee(db, w["academy"], None, "100", name="Old registration")
    enroll(db, w["a"], w["zain"])
    assert generate_invoices(db, TODAY).created == 1
    old.is_active = False
    add_fee(db, w["academy"], None, "150", name="New registration")  # same scope and cycle: replaced
    quarterly = add_fee(db, w["academy"], None, "50", cycle="quarterly", name="Other cycle")  # not a replacement
    assert generate_invoices(db, TODAY).created == 1
    assert invoices(db)[-1].fee_structure_id == quarterly.id


def test_two_fees_side_by_side_are_both_charged(w):
    db = w["db"]
    add_fee(db, w["academy"], w["a"], "1000", name="Tuition")
    add_fee(db, w["academy"], w["a"], "200", name="Books")
    enroll(db, w["a"], w["zain"])
    assert generate_invoices(db, TODAY).created == 2


def test_command_rejects_a_bad_date(capsys):
    assert generate.main(["--date", "2026-13-40"]) == 1
    assert "--date" in capsys.readouterr().err


# --- the reminder ---

def seed_invoice(w, **changes):
    db = w["db"]
    add_fee(db, w["academy"], w["a"], "1000")
    enroll(db, w["a"], w["zain"])
    generate_invoices(db, date.today())
    inv = invoices(db)[0]
    for key, value in changes.items():
        setattr(inv, key, value)
    db.commit()
    return inv


@pytest.fixture()
def admin(client, w):
    assert login(client, "admin@mine.test").status_code == 200
    return client


def test_reminder_sends_one_email_to_the_student(admin, w, mail):
    inv = seed_invoice(w)
    r = admin.post(f"/api/admin/invoices/{inv.id}/reminder")
    assert r.status_code == 200 and r.json() == {"email_sent": True}
    [msg] = mail.sent
    assert msg.to == "zain@mine.test" and msg.kind == "invoice_reminder"
    assert f"INV-{inv.id:05d}" in msg.body_text and "1165.00 PKR" in msg.body_text and "is due on" in msg.body_text


def test_overdue_reminder_says_it_was_due(admin, w, mail):
    inv = seed_invoice(w, due_date=date.today() - timedelta(days=3))
    assert admin.post(f"/api/admin/invoices/{inv.id}/reminder").json() == {"email_sent": True}
    assert "was due on" in mail.sent[0].body_text


def test_reminder_when_the_email_fails_is_still_200_and_says_so(admin, w, mail):
    inv = seed_invoice(w)
    mail.fail = True
    r = admin.post(f"/api/admin/invoices/{inv.id}/reminder")
    assert r.status_code == 200 and r.json() == {"email_sent": False} and mail.sent == []


def test_reminder_for_a_paid_invoice_is_409_and_sends_nothing(admin, w, mail):
    inv = seed_invoice(w, paid_at=utcnow())
    r = admin.post(f"/api/admin/invoices/{inv.id}/reminder")
    assert r.status_code == 409 and r.json()["error"]["code"] == "invoice_paid" and mail.sent == []


def test_reminder_for_a_deactivated_student_is_409(admin, w, mail):
    inv = seed_invoice(w)
    w["zain"].is_active = False
    w["db"].commit()
    r = admin.post(f"/api/admin/invoices/{inv.id}/reminder")
    assert r.status_code == 409 and r.json()["error"]["code"] == "student_inactive" and mail.sent == []


def test_reminder_unknown_or_other_academys_invoice_is_404(client, w, mail):
    db = w["db"]
    inv = seed_invoice(w)
    other = Academy(name="Other Academy")
    db.add(other)
    db.commit()
    add_user(db, other, "admin@other.test", Role.ACADEMY_ADMIN, name="Other Admin")
    assert login(client, "admin@other.test").status_code == 200
    for target in (inv.id, 99999):
        r = client.post(f"/api/admin/invoices/{target}/reminder")
        assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
    assert mail.sent == []


def test_reminder_is_for_the_academy_admin_only(client, w, mail):
    inv = seed_invoice(w)
    assert client.post(f"/api/admin/invoices/{inv.id}/reminder").status_code == 401
    assert login(client, "zain@mine.test").status_code == 200
    assert client.post(f"/api/admin/invoices/{inv.id}/reminder").status_code == 403
    assert mail.sent == []


def test_generated_invoices_show_in_the_admin_list(admin, w):
    seed_invoice(w)
    body = admin.get("/api/admin/invoices").json()
    assert body["counts"] == {"paid": 0, "unpaid": 1, "overdue": 0}
    assert body["invoices"][0]["total"] == "1165.00" and body["invoices"][0]["student"]["full_name"] == "Zain Malik"
