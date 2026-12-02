"""S2-14 and S2-18 tables: what the database itself refuses. APIs are tested by their owners."""
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import (Academy, Class, Enrollment, FeeStructure, GradeRecord, Invoice, InvoiceLine, Role, Term,
                        term_for_date)
from test_auth_api import make_user

START, END = date(2026, 9, 1), date(2026, 12, 18)


@pytest.fixture()
def world(db_session):
    academy = Academy(name="Model academy")
    db_session.add(academy)
    db_session.commit()
    users = {}
    for name, role in (("tutor", Role.TUTOR), ("zain", Role.STUDENT)):
        users[name] = make_user(db_session, email=f"{name}@models.test", role=role)
        users[name].academy_id = academy.id
    cls = Class(academy_id=academy.id, tutor_user_id=users["tutor"].id, name="Math", subject="Math", code="M1",
                start_date=START, end_date=END)
    db_session.add(cls)
    db_session.flush()
    enrollment = Enrollment(class_id=cls.id, student_user_id=users["zain"].id, start_date=START)
    fee = FeeStructure(academy_id=academy.id, class_id=cls.id, name="Math monthly", amount=Decimal("120.00"))
    term = Term(academy_id=academy.id, name="Term 1", start_date=START, end_date=END)
    db_session.add_all([enrollment, fee, term])
    db_session.commit()
    return {"academy": academy, "enrollment": enrollment, "fee": fee, "term": term, **users}


def invoice(world, **changes):
    values = dict(academy_id=world["academy"].id, enrollment_id=world["enrollment"].id,
                  student_user_id=world["zain"].id, fee_structure_id=world["fee"].id,
                  period_start=date(2026, 10, 1), period_end=date(2026, 10, 31), due_date=date(2026, 10, 15),
                  currency="PKR", tax_rate=Decimal("16.50"), subtotal=Decimal("120.00"),
                  tax_amount=Decimal("19.80"), total=Decimal("139.80"))
    values.update(changes)
    return Invoice(**values)


def refused(db, row):
    db.add(row)
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()


def test_one_invoice_per_student_fee_and_period(db_session, world):
    first = invoice(world, lines=[InvoiceLine(description="Math monthly", amount=Decimal("120.00"))])
    db_session.add(first)
    db_session.commit()
    db_session.expire_all()
    assert first.total == Decimal("139.80") and first.paid_at is None
    assert [line.amount for line in first.lines] == [Decimal("120.00")]
    refused(db_session, invoice(world))  # NFR-7
    db_session.add(invoice(world, period_start=date(2026, 11, 1), period_end=date(2026, 11, 30)))
    db_session.commit()


def test_bad_money_values_are_refused(db_session, world):
    academy_id = world["academy"].id
    refused(db_session, FeeStructure(academy_id=academy_id, name="Free", amount=Decimal("0")))
    refused(db_session, FeeStructure(academy_id=academy_id, name="Odd", amount=Decimal("1"), billing_cycle="daily"))
    refused(db_session, invoice(world, total=Decimal("-1")))


@pytest.mark.parametrize("score", ["-0.01", "100.01"])
def test_score_out_of_range_is_refused(db_session, world, score):
    refused(db_session, GradeRecord(enrollment_id=world["enrollment"].id, term_id=world["term"].id,
                                    score=Decimal(score), recorded_by_user_id=world["tutor"].id))


def test_a_changed_grade_is_a_new_row_and_terms_are_found_by_date(db_session, world):
    for score in ("0", "100"):
        db_session.add(GradeRecord(enrollment_id=world["enrollment"].id, term_id=world["term"].id,
                                   score=Decimal(score), recorded_by_user_id=world["tutor"].id))
        db_session.commit()
    rows = db_session.query(GradeRecord).order_by(GradeRecord.id).all()
    assert [(r.title, r.score) for r in rows] == [("Term grade", Decimal("0")), ("Term grade", Decimal("100"))]
    academy_id = world["academy"].id
    assert term_for_date(db_session, academy_id, END).name == "Term 1"
    assert term_for_date(db_session, academy_id, date(2027, 1, 1)) is None
    assert term_for_date(db_session, academy_id + 1, START) is None
    refused(db_session, Term(academy_id=academy_id, name="Term 1", start_date=START, end_date=END))
