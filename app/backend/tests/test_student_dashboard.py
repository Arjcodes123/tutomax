"""S2-11: GET /api/student/dashboard (contract 19). Rows are inserted by the test."""
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

import pytest

from app.models import (Academy, Attendance, Class, ClassSession, Enrollment, FeeStructure, GradeRecord, Invoice, Role,
                        Term, User, UserStatus)
from test_auth_api import login, make_user

TODAY = date.today()
URL = "/api/student/dashboard"


def person(db, academy, email, role, name):
    user = make_user(db, email=email, role=role)
    user.academy_id, user.full_name = academy.id, name
    db.commit()
    return user


def add(db, row):
    db.add(row)
    db.commit()
    return row


@pytest.fixture()
def world(db_session):
    db = db_session
    academy = add(db, Academy(name="Mine", currency="PKR"))
    other = add(db, Academy(name="Other", currency="USD"))
    w = {"academy": academy, "other": other,
         "tutor": person(db, academy, "tutor@mine.test", Role.TUTOR, "Tutor"),
         "me": person(db, academy, "me@mine.test", Role.STUDENT, "Zain Malik"),
         "mate": person(db, academy, "mate@mine.test", Role.STUDENT, "Sara")}
    for key, name, active in (("math", "Math 101", True), ("old", "Old Class", True), ("later", "Later", True),
                              ("off", "Switched Off", False)):
        w[key] = add(db, Class(academy_id=academy.id, tutor_user_id=w["tutor"].id, name=name, subject=name, code=key,
                               room="Room 2" if key == "math" else None, is_active=active,
                               start_date=TODAY - timedelta(days=100)))
    me = w["me"].id
    w["e_math"] = add(db, Enrollment(class_id=w["math"].id, student_user_id=me, start_date=TODAY - timedelta(days=60)))
    w["e_old"] = add(db, Enrollment(class_id=w["old"].id, student_user_id=me, start_date=TODAY - timedelta(days=90),
                                    end_date=TODAY - timedelta(days=20)))
    w["e_later"] = add(db, Enrollment(class_id=w["later"].id, student_user_id=me, start_date=TODAY + timedelta(days=5)))
    w["e_off"] = add(db, Enrollment(class_id=w["off"].id, student_user_id=me, start_date=TODAY - timedelta(days=40)))
    w["e_mate"] = add(db, Enrollment(class_id=w["math"].id, student_user_id=w["mate"].id,
                                     start_date=TODAY - timedelta(days=60)))
    return w


def session(db, cls, days, status="scheduled", hour=9):
    return add(db, ClassSession(class_id=cls.id, session_date=TODAY + timedelta(days=days), start_time=time(hour),
                                end_time=time(hour + 1), status=status))


def mark(db, w, sess, enrollment, status):
    add(db, Attendance(session_id=sess.id, student_user_id=enrollment.student_user_id, enrollment_id=enrollment.id,
                       status=status, marked_by_user_id=w["tutor"].id))


def get(client, user):
    client.cookies.clear()
    assert login(client, user.email).status_code == 200
    return client.get(URL)


def test_empty_student(client, db_session):
    academy = add(db_session, Academy(name="Mine", currency="PKR"))
    student = person(db_session, academy, "new@mine.test", Role.STUDENT, "New Student")
    assert get(client, student).json() == {
        "student": {"id": student.id, "full_name": "New Student"},
        "attendance": {"present": 0, "absent": 0, "percent": None}, "history": [], "upcoming": [],
        "amount_due": {"amount": "0.00", "currency": "PKR", "unpaid_invoices": 0}, "latest_grade": None,
        "enrollments": []}


def test_history_and_attendance_own_marks_only_ended_kept_cancelled_and_future_left_out(client, db_session, world):
    db, w = db_session, world
    add(db, Term(academy_id=w["academy"].id, name="Term A", start_date=TODAY - timedelta(days=15), end_date=TODAY))
    for days, status in ((-3, "present"), (-10, "present"), (0, "absent")):
        s = session(db, w["math"], days)
        mark(db, w, s, w["e_math"], status)
        mark(db, w, s, w["e_mate"], "absent")  # a classmate's marks must never count
    mark(db, w, session(db, w["old"], -30), w["e_old"], "present")  # ended enrollment: still there
    mark(db, w, session(db, w["math"], -2, status="cancelled"), w["e_math"], "absent")
    mark(db, w, session(db, w["math"], 2), w["e_math"], "present")  # a future mark
    d = get(client, w["me"]).json()
    assert [(h["date"], h["class_name"], h["status"], h["term_name"]) for h in d["history"]] == [
        (TODAY.isoformat(), "Math 101", "absent", "Term A"),
        ((TODAY - timedelta(days=3)).isoformat(), "Math 101", "present", "Term A"),
        ((TODAY - timedelta(days=10)).isoformat(), "Math 101", "present", "Term A"),
        ((TODAY - timedelta(days=30)).isoformat(), "Old Class", "present", None)]
    assert d["attendance"] == {"present": 3, "absent": 1, "percent": 75}


def test_percent_is_a_whole_number_half_up():
    from app.student.service import _percent
    assert [_percent(11, 12), _percent(2, 3), _percent(1, 8), _percent(0, 4), _percent(0, 0)] == [92, 67, 13, 0, None]


def test_upcoming_follows_the_enrollment_dates(client, db_session, world):
    db, w = db_session, world
    ending = w["e_math"]
    ending.end_date = TODAY + timedelta(days=7)
    db.commit()
    session(db, w["math"], -1)                           # past
    session(db, w["math"], 7)                            # last day of the enrollment
    session(db, w["math"], 0, hour=15)                   # today
    session(db, w["math"], 8)                            # after the end date (FR-5.5)
    session(db, w["math"], 3, status="cancelled")
    session(db, w["old"], 1)                             # ended enrollment
    session(db, w["later"], 4)                           # before the enrollment starts
    session(db, w["later"], 6, hour=11)
    session(db, w["later"], 13)                          # last day of the window
    session(db, w["later"], 14)                          # outside the window
    session(db, w["off"], 1)                             # deactivated class
    rows = get(client, w["me"]).json()["upcoming"]
    assert [((date.fromisoformat(r["date"]) - TODAY).days, r["class_name"]) for r in rows] == [
        (0, "Math 101"), (6, "Later"), (7, "Math 101"), (13, "Later")]
    assert rows[0] == {"date": TODAY.isoformat(), "start": "15:00", "end": "16:00", "class_name": "Math 101",
                       "room": "Room 2"}
    assert rows[1]["room"] is None


def test_enrollments_amount_due_and_latest_grade(client, db_session, world):
    db, w = db_session, world
    fee = add(db, FeeStructure(academy_id=w["academy"].id, class_id=w["math"].id, name="Math fee",
                               amount=Decimal("100"), billing_cycle="monthly"))
    for enrollment, total, month, paid in ((w["e_math"], "100.10", 1, False), (w["e_math"], "200.20", 2, False),
                                           (w["e_math"], "999.00", 3, True), (w["e_mate"], "555.00", 1, False)):
        add(db, Invoice(academy_id=w["academy"].id, enrollment_id=enrollment.id,
                        student_user_id=enrollment.student_user_id, fee_structure_id=fee.id,
                        period_start=date(2026, month, 1), period_end=date(2026, month, 28),
                        due_date=date(2026, month, 28), currency="PKR", tax_rate=Decimal("0"), subtotal=Decimal(total),
                        tax_amount=Decimal("0"), total=Decimal(total),
                        paid_at=datetime.now(timezone.utc) if paid else None))
    term = add(db, Term(academy_id=w["academy"].id, name="Term A", start_date=TODAY - timedelta(days=15),
                        end_date=TODAY))
    for enrollment, score in ((w["e_old"], "60"), (w["e_math"], "78.5"), (w["e_mate"], "99")):
        add(db, GradeRecord(enrollment_id=enrollment.id, term_id=term.id, score=Decimal(score),
                            recorded_by_user_id=w["tutor"].id))
    d = get(client, w["me"]).json()
    assert d["amount_due"] == {"amount": "300.30", "currency": "PKR", "unpaid_invoices": 2}
    assert d["amount_due"]["amount"] == client.get("/api/me/invoices").json()["amount_owed"]
    assert d["latest_grade"] == {"score": 78.5, "class_name": "Math 101", "term_name": "Term A"}
    assert [(e["class_name"], e["status"]) for e in d["enrollments"]] == [
        ("Later", "Upcoming"), ("Switched Off", "Active"), ("Math 101", "Active"), ("Old Class", "Ended")]
    assert d["enrollments"][3] == {"id": w["e_old"].id, "class_name": "Old Class", "subject": "Old Class",
                                   "start_date": (TODAY - timedelta(days=90)).isoformat(),
                                   "end_date": (TODAY - timedelta(days=20)).isoformat(), "status": "Ended"}


def test_only_a_signed_in_student(client, db_session, world):
    db, w = db_session, world
    assert client.get(URL).status_code == 401
    for role in (Role.PARENT, Role.TUTOR, Role.ACADEMY_ADMIN):
        user = person(db, w["academy"], f"{role.value}@roles.test", role, "X")
        r = get(client, user)
        assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"
    platform = make_user(db, email="platform@roles.test", role=Role.PLATFORM_ADMIN)
    platform.academy_id = None
    db.commit()
    assert get(client, platform).status_code == 403
    waiting = person(db, w["academy"], "waiting@roles.test", Role.TUTOR, "Waiting")
    client.cookies.clear()
    assert login(client, waiting.email).status_code == 200
    waiting.status = UserStatus.PENDING
    db.commit()
    assert client.get(URL).json()["error"]["code"] == "account_pending"
