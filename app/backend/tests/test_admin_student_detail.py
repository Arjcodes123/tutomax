"""S2-18 and S2-09 (Product Owner): edit a term, student detail (screen 21), leaving the academy, student grades list.
Rows are inserted by the test; every number is compared with a count made in code."""
from datetime import date, time, timedelta
from decimal import Decimal

import pytest

from app.models import (Academy, Attendance, Class, ClassSession, Enrollment, GradeRecord, Role, Term, User)
from test_auth_api import login, make_user

TODAY = date.today()


def day(n):
    return TODAY + timedelta(days=n)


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
    w = {}
    for key in ("mine", "other"):
        academy = add(db, Academy(name=key, currency="PKR"))
        w[key] = {
            "academy": academy,
            "admin": person(db, academy, f"admin@{key}.test", Role.ACADEMY_ADMIN, "Admin"),
            "tutor": person(db, academy, f"tutor@{key}.test", Role.TUTOR, "Tutor"),
            "student": person(db, academy, f"student@{key}.test", Role.STUDENT, f"Student {key}"),
        }
        cls = add(db, Class(academy_id=academy.id, tutor_user_id=w[key]["tutor"].id, name="Math", subject="Maths",
                            code="M", start_date=day(-100)))
        w[key]["cls"] = cls
        w[key]["enr"] = add(db, Enrollment(class_id=cls.id, student_user_id=w[key]["student"].id, start_date=day(-60)))
        w[key]["t1"] = add(db, Term(academy_id=academy.id, name="Term 1", start_date=day(-90), end_date=day(-31)))
        w[key]["t2"] = add(db, Term(academy_id=academy.id, name="Term 2", start_date=day(-30), end_date=day(30)))
    return w


def sign_in(client, who):
    client.cookies.clear()
    assert login(client, who).status_code == 200


def marks(db, w, statuses):
    """One session per past day, newest day last; returns the statuses counted in code."""
    for i, status in enumerate(statuses):
        s = add(db, ClassSession(class_id=w["cls"].id, session_date=day(-len(statuses) + i), start_time=time(9),
                                 end_time=time(10), status="scheduled"))
        add(db, Attendance(session_id=s.id, student_user_id=w["student"].id, enrollment_id=w["enr"].id,
                           status=status, marked_by_user_id=w["tutor"].id))


# ---- edit a term -------------------------------------------------------------------------------------------------
def put(client, term, **body):
    data = {"name": term.name, "start_date": term.start_date.isoformat(), "end_date": term.end_date.isoformat()}
    data.update(body)
    return client.put(f"/api/admin/terms/{term.id}", json=data)


def test_term_edit_renames_and_moves_dates(client, world):
    sign_in(client, "admin@mine.test")
    t2 = world["mine"]["t2"]
    r = put(client, t2, name=" Spring ", end_date=day(60).isoformat())
    assert r.status_code == 200 and r.json()["name"] == "Spring" and r.json()["end_date"] == day(60).isoformat()
    assert r.json()["is_current"] is True
    assert put(client, t2).status_code == 200  # saving the same values again is fine (no clash with itself)
    assert [t["name"] for t in client.get("/api/terms").json()["terms"]] == ["Spring", "Term 1"]


def test_term_edit_refuses_clashes_and_foreign_ids(client, db_session, world):
    sign_in(client, "admin@mine.test")
    t1, t2 = world["mine"]["t1"], world["mine"]["t2"]
    r = put(client, t2, name="term 1")
    assert r.status_code == 409 and r.json()["error"]["code"] == "term_exists"
    r = put(client, t2, start_date=day(-40).isoformat())
    assert r.status_code == 409 and r.json()["error"]["code"] == "term_overlap" and "Term 1" in r.json()["error"]["message"]
    r = put(client, t2, start_date=day(10).isoformat(), end_date=day(5).isoformat())
    assert r.status_code == 422 and "end_date" in r.json()["error"]["fields"]
    assert put(client, t2, name=" ").status_code == 422
    assert client.put(f"/api/admin/terms/{world['other']['t1'].id}", json={
        "name": "x", "start_date": day(0).isoformat(), "end_date": day(1).isoformat()}).status_code == 404
    assert client.put("/api/admin/terms/999999", json={
        "name": "x", "start_date": day(0).isoformat(), "end_date": day(1).isoformat()}).status_code == 404
    db_session.refresh(t1), db_session.refresh(t2)
    assert (t1.name, t2.name) == ("Term 1", "Term 2")
    sign_in(client, "tutor@mine.test")
    assert put(client, t2).status_code == 403


def test_grade_rows_survive_a_rename(client, db_session, world):
    w = world["mine"]
    add(db_session, GradeRecord(enrollment_id=w["enr"].id, term_id=w["t2"].id, title="Term grade",
                                score=Decimal("71.5"), recorded_by_user_id=w["tutor"].id))
    sign_in(client, "admin@mine.test")
    assert put(client, w["t2"], name="Autumn").status_code == 200
    rows = client.get(f"/api/admin/grades?student_user_id={w['student'].id}").json()["grades"]
    assert [(g["term"]["name"], g["score"]) for g in rows] == [("Autumn", 71.5)]


# ---- student detail (screen 21) --------------------------------------------------------------------------------
def test_detail_numbers_equal_the_rows(client, db_session, world):
    w = world["mine"]
    statuses = ["present", "present", "absent", "present", "absent"]
    marks(db_session, w, statuses)
    add(db_session, GradeRecord(enrollment_id=w["enr"].id, term_id=w["t2"].id, title="Term grade",
                                score=Decimal("80"), recorded_by_user_id=w["tutor"].id))
    sign_in(client, "admin@mine.test")
    r = client.get(f"/api/admin/students/{w['student'].id}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["student"]["email"] == "student@mine.test" and body["status"] == "Active"
    present = statuses.count("present")
    assert body["attendance"] == {"present": present, "absent": len(statuses) - present,
                                  "percent": round(100 * present / len(statuses))}
    assert len(body["history"]) == len(statuses) and body["history"][0]["date"] > body["history"][-1]["date"]
    assert body["latest_grade"]["score"] == 80 and len(body["grades"]) == 1
    assert [e["class_name"] for e in body["enrollments"]] == ["Math"]
    assert body["invoices"]["list"] == [] and body["invoices"]["amount_owed"] == "0.00"


def test_detail_is_for_students_of_the_own_academy_only(client, world):
    sign_in(client, "admin@mine.test")
    assert client.get(f"/api/admin/students/{world['other']['student'].id}").status_code == 404
    assert client.get(f"/api/admin/students/{world['mine']['tutor'].id}").status_code == 404
    assert client.get("/api/admin/students/999999").status_code == 404
    assert client.get("/api/admin/students/0").status_code == 422
    for who in ("tutor", "student"):
        sign_in(client, f"{who}@mine.test")
        assert client.get(f"/api/admin/students/{world['mine']['student'].id}").status_code == 403


# ---- leaving the academy ---------------------------------------------------------------------------------------
def test_leave_ends_enrollments_switches_off_and_keeps_history(client, db_session, world):
    w = world["mine"]
    marks(db_session, w, ["present", "absent"])
    sign_in(client, "admin@mine.test")
    r = client.post(f"/api/admin/students/{w['student'].id}/leave", json={"leave_date": TODAY.isoformat()})
    assert r.status_code == 200 and r.json()["enrollments_ended"] == 1, r.text
    db_session.refresh(w["enr"]), db_session.refresh(w["student"])
    assert w["enr"].end_date == TODAY and w["student"].is_active is False
    assert db_session.query(Attendance).filter_by(student_user_id=w["student"].id).count() == 2  # nothing deleted
    body = client.get(f"/api/admin/students/{w['student'].id}").json()  # history stays readable
    assert body["student"]["is_active"] is False and body["attendance"]["present"] == 1 and body["status"] == "Account off"
    assert client.post(f"/api/admin/students/{w['student'].id}/leave", json={"leave_date": TODAY.isoformat()}).status_code == 409
    sign_in_failed = login(client, "student@mine.test")
    assert sign_in_failed.status_code in (401, 403)
    assert db_session.get(User, world["other"]["student"].id).is_active is True


def test_leave_date_may_not_cut_attendance_or_future_start(client, db_session, world):
    w = world["mine"]
    marks(db_session, w, ["present"])  # one mark at TODAY - 1
    sign_in(client, "admin@mine.test")
    url = f"/api/admin/students/{w['student'].id}/leave"
    r = client.post(url, json={"leave_date": day(-70).isoformat()})
    assert r.status_code == 422 and "leave_date" in r.json()["error"]["fields"]
    for bad in ({}, {"leave_date": "05/01/2027"}, {"leave_date": 1767225600}, {"leave_date": "2101-01-01"}):
        assert client.post(url, json=bad).status_code == 422, bad
    db_session.refresh(w["student"])
    assert w["student"].is_active is True
    assert client.post(f"/api/admin/students/{world['other']['student'].id}/leave",
                       json={"leave_date": TODAY.isoformat()}).status_code == 404


def test_leave_cuts_a_later_end_but_not_an_earlier_one(client, db_session, world):
    w = world["mine"]
    w["enr"].end_date = day(40)
    done = add(db_session, Enrollment(class_id=w["cls"].id, student_user_id=w["student"].id, start_date=day(-99),
                                      end_date=day(-70)))
    db_session.commit()
    sign_in(client, "admin@mine.test")
    r = client.post(f"/api/admin/students/{w['student'].id}/leave", json={"leave_date": TODAY.isoformat()})
    assert r.status_code == 200 and r.json()["enrollments_ended"] == 1
    db_session.refresh(w["enr"]), db_session.refresh(done)
    assert w["enr"].end_date == TODAY and done.end_date == day(-70)


# ---- student's own grades --------------------------------------------------------------------------------------
def test_student_grades_list_is_own_only_and_keeps_old_values(client, db_session, world):
    w, o = world["mine"], world["other"]
    for score in ("50", "65"):
        add(db_session, GradeRecord(enrollment_id=w["enr"].id, term_id=w["t2"].id, title="Test 1", score=Decimal(score),
                                    recorded_by_user_id=w["tutor"].id))
    add(db_session, GradeRecord(enrollment_id=o["enr"].id, term_id=o["t2"].id, title="Test 1", score=Decimal("99"),
                                recorded_by_user_id=o["tutor"].id))
    sign_in(client, "student@mine.test")
    r = client.get("/api/student/grades")
    assert r.status_code == 200
    assert [g["score"] for g in r.json()["grades"]] == [65, 50]  # newest first, older value kept
    assert r.json()["student"]["id"] == w["student"].id
    for who in ("tutor", "admin"):
        sign_in(client, f"{who}@mine.test")
        assert client.get("/api/student/grades").status_code == 403
    client.cookies.clear()
    assert client.get("/api/student/grades").status_code == 401
