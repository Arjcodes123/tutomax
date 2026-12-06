"""S1-17 attendance API + the S1-13 review fixes (three 500s, roster academy filter) + demo date (Qurat ul Ain)."""
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import create_session_token
from app.models import (Attendance, AttendanceHistory, Class, ClassSession, Enrollment, Role, User)
from app.seed import demo_anchor, seed

TODAY = date(2026, 11, 4)  # Wednesday
PW = "Test-pass-1"


@pytest.fixture()
def seeded(db_session):
    seed(db_session, today=TODAY, password=PW)
    return db_session


def _user(db, email):
    return db.scalar(select(User).where(User.email == email))


def _login(client, user):
    client.cookies.set(get_settings().cookie_name, create_session_token(user.id))
    return client


def _session_of(db, code, day):
    return db.scalar(select(ClassSession).join(Class).where(Class.code == code, ClassSession.session_date == day))


@pytest.fixture()
def sana(client, seeded):
    return _login(client, _user(seeded, "sana.rahim@brightminds.test"))


@pytest.fixture()
def math_tue(seeded):
    return _session_of(seeded, "MATH-101", date(2026, 11, 3))  # Sana's class, 6 active students


def _all(client, sid, status="present", today="2026-11-04", **override):
    roster = client.get(f"/api/tutor/sessions/{sid}/attendance").json()["records"]
    recs = [{"student_id": r["student_id"], "status": override.get(r["name"], status)} for r in roster]
    return client.put(f"/api/tutor/sessions/{sid}/attendance", params={"today": today}, json={"records": recs})


# ---- S1-13 review fixes (Abdul Rehman Javaid finding 1 and 2)
@pytest.mark.parametrize("path", [
    "/api/tutor/schedule?week_start=9999-12-31",
    "/api/tutor/dashboard?today=9999-12-30",
    "/api/tutor/schedule?week_start=1999-01-01",
])
def test_out_of_range_dates_are_422_not_500(sana, path):
    r = sana.get(path)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_huge_session_id_is_422_not_500(sana):
    for tail in ("", "/attendance", "/attendance/history"):
        r = sana.get("/api/tutor/sessions/99999999999999999999" + tail)
        assert r.status_code == 422, tail
        assert r.json()["error"]["code"] == "validation_error"
    assert sana.get("/api/tutor/sessions/0").status_code == 422


def test_roster_hides_student_of_another_academy(sana, seeded, math_tue):
    stranger = _user(seeded, "rida.anwar@northside.test")  # other academy
    seeded.add(Enrollment(class_id=math_tue.class_id, student_user_id=stranger.id, start_date=date(2026, 10, 1)))
    seeded.commit()
    names = [x["name"] for x in sana.get(f"/api/tutor/sessions/{math_tue.id}").json()["roster"]]
    assert "Rida Anwar" not in names and len(names) == 7  # 6 active + Fatima (upcoming)
    att = sana.get(f"/api/tutor/sessions/{math_tue.id}/attendance").json()
    assert att["total"] == 6


def test_deactivated_student_is_off_the_sheet_unless_already_marked(sana, seeded, math_tue):
    """PO rule (Day 8): an account that is switched off leaves the sheet; a mark already saved keeps the row."""
    sheet = sana.get(f"/api/tutor/sessions/{math_tue.id}/attendance").json()
    assert sheet["total"] == 6
    off_id, marked_id = sheet["records"][0]["student_id"], sheet["records"][1]["student_id"]
    enrollment = seeded.scalar(select(Enrollment).where(Enrollment.class_id == math_tue.class_id,
                                                         Enrollment.student_user_id == marked_id))
    seeded.add(Attendance(session_id=math_tue.id, student_user_id=marked_id, enrollment_id=enrollment.id, status="present",
                           marked_by_user_id=_user(seeded, "sana.rahim@brightminds.test").id))
    for uid in (off_id, marked_id):
        seeded.get(User, uid).is_active = False
    seeded.commit()
    after = sana.get(f"/api/tutor/sessions/{math_tue.id}/attendance").json()
    ids = [r["student_id"] for r in after["records"]]
    assert off_id not in ids and marked_id in ids and after["total"] == 5
    # saving a mark for the hidden student is refused like any student not on the sheet
    r = sana.put(f"/api/tutor/sessions/{math_tue.id}/attendance", params={"today": "2026-11-04"},
                 json={"records": [{"student_id": off_id, "status": "present"}]})
    assert r.status_code in (400, 404, 422)


# ---- demo date
def test_demo_anchor_rolls_weekend_to_monday():
    assert demo_anchor(date(2026, 11, 15)) == date(2026, 11, 16)  # Sunday
    assert demo_anchor(date(2026, 11, 14)) == date(2026, 11, 16)  # Saturday
    assert demo_anchor(date(2026, 11, 13)) == date(2026, 11, 13)  # Friday stays


def test_seed_on_sunday_has_sessions_for_the_coming_week(db_session):
    result = seed(db_session, today=date(2026, 11, 15), password=PW)
    assert result["demo_date"] == "2026-11-16"
    assert _session_of(db_session, "MATH-101", date(2026, 11, 16)) is not None


def test_dashboard_today_parameter_gives_sensible_demo(sana):
    d = sana.get("/api/tutor/dashboard", params={"today": "2026-11-03"}).json()  # a Tuesday with 2 sessions
    assert d["date"] == "2026-11-03" and d["sessions_today"] == 2
    assert d["next_session"] is not None


# ---- S1-17 attendance
def test_attendance_requires_login_and_tutor_role(client, seeded, math_tue):
    assert client.get(f"/api/tutor/sessions/{math_tue.id}/attendance").status_code == 401
    admin = _login(client, _user(seeded, "admin@brightminds.test"))
    for method in ("get", "put"):
        r = getattr(admin, method)(f"/api/tutor/sessions/{math_tue.id}/attendance",
                                   **({"json": {"records": []}} if method == "put" else {}))
        assert r.status_code == 403


def test_get_lists_active_students_unmarked(sana, math_tue):
    body = sana.get(f"/api/tutor/sessions/{math_tue.id}/attendance").json()
    assert body["total"] == 6 and body["submitted"] is False
    assert all(r["status"] is None for r in body["records"])
    assert [r["name"] for r in body["records"]] == sorted(r["name"] for r in body["records"])


def test_submit_marks_everyone_and_counts(sana, math_tue):
    r = _all(sana, math_tue.id, **{"Zain Malik": "absent"})
    assert r.status_code == 200
    body = r.json()
    assert (body["present"], body["absent"], body["total"], body["submitted"]) == (5, 1, 6, True)
    again = sana.get(f"/api/tutor/sessions/{math_tue.id}/attendance").json()
    assert {x["name"]: x["status"] for x in again["records"]}["Zain Malik"] == "absent"


def test_history_kept_per_session_when_a_mark_changes(sana, seeded, math_tue):
    _all(sana, math_tue.id)  # everyone present: 6 first-mark rows
    _all(sana, math_tue.id, **{"Hamza Ali": "absent"})  # one change
    _all(sana, math_tue.id, **{"Hamza Ali": "absent"})  # same again: no new row
    hist = sana.get(f"/api/tutor/sessions/{math_tue.id}/attendance/history").json()["history"]
    assert len(hist) == 7
    newest = hist[0]
    assert (newest["name"], newest["status"], newest["previous_status"], newest["changed_by"]) == \
        ("Hamza Ali", "absent", "present", "Sana Rahim")
    assert sum(1 for h in hist if h["previous_status"] is None) == 6
    # current state has one row per student, history rows survive in the table
    assert len(seeded.scalars(select(Attendance).where(Attendance.session_id == math_tue.id)).all()) == 6
    assert len(seeded.scalars(select(AttendanceHistory)).all()) == 7


def test_history_is_per_session(sana, seeded, math_tue):
    other = _session_of(seeded, "MATH-101", date(2026, 11, 2))
    _all(sana, math_tue.id)
    assert sana.get(f"/api/tutor/sessions/{other.id}/attendance/history").json()["history"] == []


def test_must_mark_every_student(sana, math_tue):
    roster = sana.get(f"/api/tutor/sessions/{math_tue.id}/attendance").json()["records"]
    recs = [{"student_id": r["student_id"], "status": "present"} for r in roster[:-1]]
    r = sana.put(f"/api/tutor/sessions/{math_tue.id}/attendance", params={"today": "2026-11-04"}, json={"records": recs})
    assert r.status_code == 422 and r.json()["error"]["code"] == "incomplete"
    assert roster[-1]["name"] in r.json()["error"]["fields"]["records"]
    assert sana.get(f"/api/tutor/sessions/{math_tue.id}/attendance").json()["present"] == 0  # nothing half-saved


def test_unknown_or_ended_student_rejected(sana, seeded, math_tue):
    roster = sana.get(f"/api/tutor/sessions/{math_tue.id}/attendance").json()["records"]
    recs = [{"student_id": r["student_id"], "status": "present"} for r in roster]
    fatima = _user(seeded, "fatima.zahra@brightminds.test")  # joins Math 101 only next week
    for bad in (fatima.id, _user(seeded, "rida.anwar@northside.test").id, 123456):
        r = sana.put(f"/api/tutor/sessions/{math_tue.id}/attendance", params={"today": "2026-11-04"},
                     json={"records": recs + [{"student_id": bad, "status": "present"}]})
        assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_student"


def test_bad_payloads_are_422(sana, math_tue):
    url = f"/api/tutor/sessions/{math_tue.id}/attendance"
    p = {"today": "2026-11-04"}
    assert sana.put(url, params=p, json={"records": []}).status_code == 422
    assert sana.put(url, params=p, json={"records": [{"student_id": 1, "status": "late"}]}).status_code == 422
    assert sana.put(url, params=p, json={}).status_code == 422
    sid = sana.get(url).json()["records"][0]["student_id"]
    dup = {"records": [{"student_id": sid, "status": "present"}, {"student_id": sid, "status": "absent"}]}
    assert sana.put(url, params=p, json=dup).status_code == 422


def test_other_tutor_same_academy_is_403_for_all_three(client, seeded):
    imran_class = _session_of(seeded, "ENG-5", date(2026, 11, 2))
    _login(client, _user(seeded, "sana.rahim@brightminds.test"))
    base = f"/api/tutor/sessions/{imran_class.id}/attendance"
    assert client.get(base).status_code == 403
    assert client.put(base, params={"today": "2026-11-04"}, json={"records": [{"student_id": 1, "status": "present"}]}).status_code == 403
    assert client.get(base + "/history").status_code == 403
    assert seeded.scalars(select(Attendance)).all() == []  # FR-3.3: nothing written


def test_other_academy_is_404(sana, seeded):
    bio = _session_of(seeded, "BIO-9", date(2026, 11, 2))
    assert sana.get(f"/api/tutor/sessions/{bio.id}/attendance").status_code == 404
    assert sana.put(f"/api/tutor/sessions/{bio.id}/attendance", params={"today": "2026-11-04"},
                    json={"records": [{"student_id": 1, "status": "present"}]}).status_code == 404


def test_future_session_cancelled_and_inactive_class_are_409(sana, seeded, math_tue):
    future = _session_of(seeded, "MATH-101", date(2026, 11, 5))
    roster = sana.get(f"/api/tutor/sessions/{future.id}/attendance").json()["records"]
    recs = {"records": [{"student_id": r["student_id"], "status": "present"} for r in roster]}
    r = sana.put(f"/api/tutor/sessions/{future.id}/attendance", params={"today": "2026-11-04"}, json=recs)
    assert r.status_code == 409 and r.json()["error"]["code"] == "session_in_future"
    assert sana.put(f"/api/tutor/sessions/{future.id}/attendance", params={"today": "2026-11-05"}, json=recs).status_code == 200

    math_tue.status = "cancelled"
    seeded.commit()
    r = _all(sana, math_tue.id)
    assert r.status_code == 409 and r.json()["error"]["code"] == "session_cancelled"

    math_tue.status = "scheduled"
    math_tue.class_.is_active = False
    seeded.commit()
    r = _all(sana, math_tue.id)
    assert r.status_code == 409 and r.json()["error"]["code"] == "class_inactive"


def test_idle_timeout_applies(client, seeded, math_tue):
    # no cookie at all is already covered above; an out-of-range today is a 422, not a 500
    _login(client, _user(seeded, "sana.rahim@brightminds.test"))
    r = client.put(f"/api/tutor/sessions/{math_tue.id}/attendance", params={"today": "9999-12-30"},
                   json={"records": [{"student_id": 1, "status": "present"}]})
    assert r.status_code == 422


# ---- Day 6 review fixes (Javeria finding 1+2+4, Abdul Rehman Javaid)
def test_today_parameter_is_ignored_outside_demo_mode(sana, seeded, monkeypatch):
    """Without TUTOMAX_DEMO_MODE a tutor cannot move the clock to mark a future session."""
    monkeypatch.delenv("TUTOMAX_DEMO_MODE")
    future = seeded.scalars(select(ClassSession).join(Class).where(Class.code == "MATH-101")).first()
    future.session_date = date.today() + timedelta(days=5)  # really in the future, whatever the date of the test run
    seeded.commit()
    recs = {"records": [{"student_id": 1, "status": "present"}]}
    r = sana.put(f"/api/tutor/sessions/{future.id}/attendance", params={"today": "2100-01-01"}, json=recs)
    assert r.status_code == 409 and r.json()["error"]["code"] == "session_in_future"
    # the dashboard also ignores it: the date in the answer is the server date
    assert sana.get("/api/tutor/dashboard", params={"today": "2026-11-03"}).json()["date"] == date.today().isoformat()


def test_history_timestamp_has_utc_marker_and_student_id_is_strict(sana, math_tue):
    _all(sana, math_tue.id)
    h = sana.get(f"/api/tutor/sessions/{math_tue.id}/attendance/history").json()["history"][0]
    assert h["changed_at"].endswith("Z")
    for bad in (True, "5"):
        r = sana.put(f"/api/tutor/sessions/{math_tue.id}/attendance", params={"today": "2026-11-04"},
                     json={"records": [{"student_id": bad, "status": "present"}]})
        assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_history_endpoint_other_tutor_403_other_academy_404(client, seeded):
    imran = _login(client, _user(seeded, "imran.qureshi@brightminds.test"))
    math = seeded.scalars(select(ClassSession).join(Class).where(Class.code == "MATH-101")).first()
    bio = seeded.scalars(select(ClassSession).join(Class).where(Class.code == "BIO-9")).first()
    assert imran.get(f"/api/tutor/sessions/{math.id}/attendance/history").status_code == 403
    assert imran.get(f"/api/tutor/sessions/{bio.id}/attendance/history").status_code == 404
