"""S2-12: attendance and revenue reports with CSV export (contract 17, FR-7.1 to 7.4). Rows are inserted by the test."""
import csv
import io
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

import pytest

from app.models import (Academy, Attendance, Class, ClassSession, Enrollment, FeeStructure, Invoice, InvoiceLine,
                        Role)
from test_auth_api import login, make_user

TODAY = date.today()
URL = "/api/admin/reports"


def person(db, academy, email, role, name):
    user = make_user(db, email=email, role=role)
    user.academy_id, user.full_name = academy.id, name
    db.commit()
    return user


@pytest.fixture()
def world(db_session):
    db = db_session
    out = {}
    for key in ("mine", "other"):
        academy = Academy(name=f"{key} academy", currency="PKR")
        db.add(academy)
        db.commit()
        admin = person(db, academy, f"admin@{key}.test", Role.ACADEMY_ADMIN, f"Admin {key}")
        tutor = person(db, academy, f"tutor@{key}.test", Role.TUTOR, f"Tutor {key}")
        s1 = person(db, academy, f"s1@{key}.test", Role.STUDENT, "Ayesha")
        s2 = person(db, academy, f"s2@{key}.test", Role.STUDENT, "=Bilal")  # a name that looks like a formula
        classes = {}
        for code, name in (("M", "Maths"), ("P", "Physics")):
            cls = Class(academy_id=academy.id, tutor_user_id=tutor.id, name=name, subject=name, code=f"{code}-{key}",
                        start_date=TODAY - timedelta(days=100))
            db.add(cls)
            classes[code] = cls
        db.commit()
        enrollments = {}
        for (c, s), student in ((("M", 1), s1), (("M", 2), s2), (("P", 1), s1)):
            e = Enrollment(class_id=classes[c].id, student_user_id=student.id, start_date=TODAY - timedelta(days=90))
            db.add(e)
            enrollments[(c, s)] = e
        db.commit()
        out[key] = dict(academy=academy, admin=admin, tutor=tutor, s1=s1, s2=s2, classes=classes, enr=enrollments)
    return out


def session(db, cls, day, status="scheduled", hour=9):
    s = ClassSession(class_id=cls.id, session_date=day, start_time=time(hour), end_time=time(hour + 1), status=status)
    db.add(s)
    db.commit()
    return s


def mark(db, w, sess, student, enrollment, status):
    db.add(Attendance(session_id=sess.id, student_user_id=student.id, enrollment_id=enrollment.id, status=status,
                      marked_by_user_id=w["tutor"].id))
    db.commit()


def sign_in(client, user):
    client.cookies.clear()
    assert login(client, user.email).status_code == 200


def attendance_world(db, w):
    d1, d2 = TODAY - timedelta(days=10), TODAY - timedelta(days=9)
    m1, m2 = session(db, w["classes"]["M"], d1), session(db, w["classes"]["M"], d2)
    p1 = session(db, w["classes"]["P"], d1, hour=11)
    cancelled = session(db, w["classes"]["M"], TODAY - timedelta(days=8), status="cancelled", hour=13)
    mark(db, w, m1, w["s1"], w["enr"][("M", 1)], "present")
    mark(db, w, m1, w["s2"], w["enr"][("M", 2)], "absent")
    mark(db, w, m2, w["s1"], w["enr"][("M", 1)], "absent")
    mark(db, w, m2, w["s2"], w["enr"][("M", 2)], "present")
    mark(db, w, p1, w["s1"], w["enr"][("P", 1)], "present")
    mark(db, w, cancelled, w["s1"], w["enr"][("M", 1)], "absent")  # must not count
    return d1


def params(**kw):
    base = dict(scope="academy", period="custom", start_date=str(TODAY - timedelta(days=30)), end_date=str(TODAY))
    base.update(kw)
    return base


def test_attendance_by_class_for_the_academy(client, db_session, world):
    w = world["mine"]
    attendance_world(db_session, w)
    sign_in(client, w["admin"])
    r = client.get(f"{URL}/attendance", params=params())
    assert r.status_code == 200
    body = r.json()
    assert body["type"] == "attendance" and body["row_label"] == "Class" and not body["empty"]
    rows = {x["label"]: x for x in body["rows"]}
    assert rows["Maths"] == {"label": "Maths", "sessions": 2, "present": 2, "absent": 2,
                             "present_percent": "50.00", "absent_percent": "50.00"}
    assert rows["Physics"]["present"] == 1 and rows["Physics"]["present_percent"] == "100.00"
    assert body["total"]["sessions"] == 3 and body["total"]["present"] == 3 and body["total"]["absent"] == 2
    assert body["total"]["present_percent"] == "60.00"  # the cancelled session is not counted


def test_attendance_scope_class_lists_students_and_scope_student_lists_classes(client, db_session, world):
    w = world["mine"]
    attendance_world(db_session, w)
    sign_in(client, w["admin"])
    r = client.get(f"{URL}/attendance", params=params(scope="class", class_id=w["classes"]["M"].id)).json()
    assert r["row_label"] == "Student" and [x["label"] for x in r["rows"]] == ["=Bilal", "Ayesha"]
    assert r["rows"][1]["present"] == 1 and r["rows"][1]["absent"] == 1
    r = client.get(f"{URL}/attendance", params=params(scope="student", student_user_id=w["s1"].id)).json()
    assert [x["label"] for x in r["rows"]] == ["Maths", "Physics"] and r["total"]["present"] == 2


def test_attendance_period_limits_and_future_sessions(client, db_session, world):
    w = world["mine"]
    attendance_world(db_session, w)
    future = session(db_session, w["classes"]["M"], TODAY + timedelta(days=2), hour=15)
    mark(db_session, w, future, w["s1"], w["enr"][("M", 1)], "present")
    sign_in(client, w["admin"])
    empty = client.get(f"{URL}/attendance", params=params(start_date=str(TODAY - timedelta(days=5)))).json()
    assert empty["empty"] and empty["rows"] == [] and empty["total"]["present_percent"] is None
    whole = client.get(f"{URL}/attendance", params=params(end_date=str(TODAY + timedelta(days=5)))).json()
    assert whole["total"]["present"] == 3  # a mark on a session in the future is not counted


def test_monthly_and_quarterly_periods_are_calendar_ones(client, world):
    sign_in(client, world["mine"]["admin"])
    r = client.get(f"{URL}/attendance", params=dict(period="monthly", start_date="2026-11-17")).json()
    assert (r["period_start"], r["period_end"]) == ("2026-11-01", "2026-11-30")
    r = client.get(f"{URL}/revenue", params=dict(period="quarterly", start_date="2026-11-17")).json()
    assert (r["period_start"], r["period_end"]) == ("2026-10-01", "2026-12-31")
    r = client.get(f"{URL}/attendance", params=dict(period="monthly", start_date="2028-02-10")).json()
    assert r["period_end"] == "2028-02-29"


def add_invoice(db, w, student, cls, total, issued, paid=None, due=None):
    fee = FeeStructure(academy_id=w["academy"].id, class_id=cls.id if cls else None, name=f"Fee {cls.name if cls else 'all'}",
                       amount=Decimal(total), billing_cycle="monthly")
    db.add(fee)
    db.commit()
    enrollment = w["enr"][("M", 1)] if student.id == w["s1"].id else w["enr"][("M", 2)]
    inv = Invoice(academy_id=w["academy"].id, enrollment_id=enrollment.id, student_user_id=student.id,
                  fee_structure_id=fee.id, period_start=issued.date().replace(day=1), period_end=issued.date(),
                  due_date=due or (issued.date() + timedelta(days=14)), currency="PKR", tax_rate=Decimal("0"),
                  subtotal=Decimal(total), tax_amount=Decimal(0), total=Decimal(total), paid_at=paid, created_at=issued)
    inv.lines = [InvoiceLine(description="x", amount=Decimal(total))]
    db.add(inv)
    db.commit()
    return inv


def utc(day, hour=10):
    return datetime(day.year, day.month, day.day, hour, tzinfo=timezone.utc)


def test_revenue_billed_collected_outstanding_and_overdue(client, db_session, world):
    w = world["mine"]
    ten, five = TODAY - timedelta(days=10), TODAY - timedelta(days=5)
    add_invoice(db_session, w, w["s1"], w["classes"]["M"], "1000.50", utc(ten), paid=utc(five))
    add_invoice(db_session, w, w["s2"], w["classes"]["M"], "500", utc(ten))  # unpaid, due in 4 days
    add_invoice(db_session, w, w["s1"], w["classes"]["P"], "700", utc(TODAY - timedelta(days=40)), due=TODAY - timedelta(days=20))
    add_invoice(db_session, w, w["s1"], None, "100", utc(TODAY - timedelta(days=40)), paid=utc(ten))  # paid inside, issued before
    sign_in(client, w["admin"])
    body = client.get(f"{URL}/revenue", params=params()).json()
    assert body["currency"] == "PKR" and body["row_label"] == "Class"
    rows = {x["label"]: x for x in body["rows"]}
    m = rows["Maths"]
    assert (m["invoices"], m["billed"], m["paid_invoices"], m["collected"], m["outstanding"], m["overdue"]) == \
        (2, "1500.50", 1, "1000.50", "500.00", "0.00")
    assert rows["Academy-wide fees"]["invoices"] == 0 and rows["Academy-wide fees"]["collected"] == "100.00"
    assert "Physics" not in rows  # issued 40 days ago, unpaid: outside a 30 day period
    assert body["total"]["billed"] == "1500.50" and body["total"]["collected"] == "1100.50"
    wide = client.get(f"{URL}/revenue", params=params(start_date=str(TODAY - timedelta(days=60)))).json()
    physics = [x for x in wide["rows"] if x["label"] == "Physics"][0]
    assert physics["outstanding"] == "700.00" and physics["overdue"] == "700.00"


def test_revenue_scopes_and_other_academy_data_is_never_included(client, db_session, world):
    w, o = world["mine"], world["other"]
    day = TODAY - timedelta(days=3)
    add_invoice(db_session, w, w["s1"], w["classes"]["M"], "300", utc(day))
    add_invoice(db_session, w, w["s2"], w["classes"]["M"], "200", utc(day))
    add_invoice(db_session, o, o["s1"], o["classes"]["M"], "9999", utc(day))
    sign_in(client, w["admin"])
    r = client.get(f"{URL}/revenue", params=params(scope="class", class_id=w["classes"]["M"].id)).json()
    assert r["row_label"] == "Student" and [(x["label"], x["billed"]) for x in r["rows"]] == [("=Bilal", "200.00"), ("Ayesha", "300.00")]
    r = client.get(f"{URL}/revenue", params=params(scope="student", student_user_id=w["s1"].id)).json()
    assert r["total"]["billed"] == "300.00"
    assert client.get(f"{URL}/revenue", params=params()).json()["total"]["billed"] == "500.00"


def test_csv_export_has_the_same_rows_and_protects_formulas(client, db_session, world):
    w = world["mine"]
    add_invoice(db_session, w, w["s2"], w["classes"]["M"], "200", utc(TODAY - timedelta(days=3)))
    attendance_world(db_session, w)
    sign_in(client, w["admin"])
    r = client.get(f"{URL}/revenue", params=params(scope="class", class_id=w["classes"]["M"].id, format="csv"))
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert r.headers["content-disposition"].startswith('attachment; filename="revenue-report-')
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
    assert rows[0][:2] == ["Report", "Revenue"] and rows[0][-2:] == ["Currency", "PKR"]
    assert rows[1][:3] == ["Student", "Invoices issued", "Billed"]
    assert rows[2][0] == "'=Bilal" and rows[2][2] == "200.00"  # the leading = is neutralised
    assert rows[-1][0] == "Total"
    r = client.get(f"{URL}/attendance", params=params(format="csv"))
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
    assert rows[1] == ["Class", "Sessions", "Present", "Present %", "Absent", "Absent %"] and rows[-1][0] == "Total"


def test_csv_starts_with_a_byte_order_mark_so_excel_reads_accented_and_urdu_names(client, db_session, world):
    w = world["mine"]
    names = ["Zoë François", "قرة العین"]  # an accented and an Urdu name
    w["s1"].full_name, w["s2"].full_name = names
    db_session.commit()
    attendance_world(db_session, w)
    sign_in(client, w["admin"])
    r = client.get(f"{URL}/attendance", params=params(scope="class", class_id=w["classes"]["M"].id, format="csv"))
    assert r.content.startswith(b"\xef\xbb\xbfReport,") and r.content.count(b"\xef\xbb\xbf") == 1
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
    assert sorted(row[0] for row in rows[2:-1]) == sorted(names)


def test_validation_and_scope_errors(client, world):
    w = world["mine"]
    sign_in(client, w["admin"])
    ok = dict(start_date="2026-11-01", end_date="2026-11-30", period="custom")

    def code(r):
        return r.status_code, r.json()["error"]["code"]
    assert code(client.get(f"{URL}/attendance")) == (422, "validation_error")  # no start date
    assert client.get(f"{URL}/attendance", params=dict(ok, end_date="2026-10-01")).json()["error"]["fields"].keys() == {"end_date"}
    assert client.get(f"{URL}/attendance", params=dict(period="custom", start_date="2026-11-01")).status_code == 422
    assert client.get(f"{URL}/attendance", params=dict(ok, start_date="2025-01-01", end_date="2026-11-30")).status_code == 422
    assert client.get(f"{URL}/attendance", params=dict(ok, scope="planet")).status_code == 422
    assert client.get(f"{URL}/attendance", params=dict(ok, period="weekly")).status_code == 422
    assert client.get(f"{URL}/attendance", params=dict(ok, format="pdf")).status_code == 422
    assert client.get(f"{URL}/attendance", params=dict(ok, scope="class")).json()["error"]["fields"].keys() == {"class_id"}
    assert client.get(f"{URL}/revenue", params=dict(ok, scope="student")).json()["error"]["fields"].keys() == {"student_user_id"}
    assert client.get(f"{URL}/revenue", params=dict(ok, scope="class", class_id=0)).status_code == 422
    assert client.get(f"{URL}/revenue", params=dict(ok, scope="class", class_id=99999)).status_code == 404
    assert client.get(f"{URL}/revenue", params=dict(ok, scope="student", student_user_id=w["tutor"].id)).status_code == 404
    other = world["other"]
    assert client.get(f"{URL}/revenue", params=dict(ok, scope="class", class_id=other["classes"]["M"].id)).status_code == 404
    assert client.get(f"{URL}/attendance", params=dict(ok, scope="student", student_user_id=other["s1"].id)).status_code == 404


def test_roles(client, world):
    w = world["mine"]
    ok = dict(start_date="2026-11-01", end_date="2026-11-30", period="custom")
    assert client.get(f"{URL}/revenue", params=ok).status_code == 401
    for who in ("tutor", "s1"):
        sign_in(client, w[who])
        assert client.get(f"{URL}/revenue", params=ok).status_code == 403
        assert client.get(f"{URL}/attendance", params=ok).status_code == 403
