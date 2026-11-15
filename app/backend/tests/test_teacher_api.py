from datetime import date

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import create_session_token
from app.models import Class, ClassSession, Role, User
from app.seed import seed

TODAY = date(2026, 11, 4)  # real calendar: Wednesday; its week starts Mon 2 Nov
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


def test_requires_login(client, seeded):
    r = client.get("/api/tutor/schedule")
    assert r.status_code == 401 and r.json()["error"]["code"] == "not_authenticated"


def test_non_tutor_forbidden(client, seeded):
    _login(client, _user(seeded, "admin@brightminds.test"))
    for path in ("/api/tutor/schedule", "/api/tutor/dashboard", "/api/tutor/sessions/1"):
        r = client.get(path)
        assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"


def test_schedule_shows_only_my_classes(client, seeded):
    _login(client, _user(seeded, "sana.rahim@brightminds.test"))
    r = client.get("/api/tutor/schedule", params={"week_start": "2026-11-04"})  # any day in the week works
    assert r.status_code == 200
    body = r.json()
    assert body["week_start"] == "2026-11-02" and body["week_end"] == "2026-11-08"
    assert body["tutor"]["name"] == "Sana Rahim"
    names = {s["class_name"] for s in body["sessions"]}
    assert names == {"Math 101", "Chem 2", "Physics 7"}  # not Imran's English 5, not Biology 9
    assert len(body["sessions"]) == 3 + 2 + 2
    keys = [(s["date"], s["start_time"]) for s in body["sessions"]]
    assert keys == sorted(keys)
    tue_math = next(s for s in body["sessions"] if s["class_name"] == "Math 101" and s["date"] == "2026-11-03")  # Tuesday
    assert tue_math["start_time"] == "09:00" and tue_math["room"] == "Room 2" and tue_math["student_count"] == 6


def test_schedule_other_week_and_empty_week(client, seeded):
    _login(client, _user(seeded, "imran.qureshi@brightminds.test"))
    nxt = client.get("/api/tutor/schedule", params={"week_start": "2026-11-09"}).json()
    assert {s["class_name"] for s in nxt["sessions"]} == {"English 5"}
    far = client.get("/api/tutor/schedule", params={"week_start": "2027-06-07"}).json()
    assert far["sessions"] == []


def test_schedule_bad_date_is_validation_error(client, seeded):
    _login(client, _user(seeded, "sana.rahim@brightminds.test"))
    r = client.get("/api/tutor/schedule", params={"week_start": "banana"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_session_detail_with_roster(client, seeded):
    _login(client, _user(seeded, "sana.rahim@brightminds.test"))
    s = _session_of(seeded, "CHEM-2", date(2026, 11, 4))
    r = client.get(f"/api/tutor/sessions/{s.id}")
    assert r.status_code == 200
    body = r.json()
    assert body["class_name"] == "Chem 2" and body["start_time"] == "11:00" and body["room"] == "Lab 1"
    roster = {x["name"]: x for x in body["roster"]}
    assert roster["Hira Noor"]["enrollment_status"] == "Ended"  # left last week
    assert roster["Ayesha Khan"]["enrollment_status"] == "Active"
    assert [x["name"] for x in body["roster"]] == sorted(roster)  # alphabetical


def test_upcoming_enrollment_status(client, seeded):
    _login(client, _user(seeded, "sana.rahim@brightminds.test"))
    s = _session_of(seeded, "MATH-101", date(2026, 11, 3))
    roster = {x["name"]: x for x in client.get(f"/api/tutor/sessions/{s.id}").json()["roster"]}
    assert roster["Fatima Zahra"]["enrollment_status"] == "Upcoming"


def test_other_tutor_same_academy_is_403(client, seeded):
    _login(client, _user(seeded, "imran.qureshi@brightminds.test"))
    s = _session_of(seeded, "MATH-101", date(2026, 11, 3))  # Sana's
    r = client.get(f"/api/tutor/sessions/{s.id}")
    assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"


def test_other_academy_and_missing_are_404(client, seeded):
    _login(client, _user(seeded, "sana.rahim@brightminds.test"))
    bio = _session_of(seeded, "BIO-9", date(2026, 11, 2))
    assert client.get(f"/api/tutor/sessions/{bio.id}").status_code == 404
    r = client.get("/api/tutor/sessions/999999")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"


def test_other_academy_tutor_sees_only_own(client, seeded):
    _login(client, _user(seeded, "omar.sheikh@northside.test"))
    body = client.get("/api/tutor/schedule", params={"week_start": "2026-11-02"}).json()
    assert {s["class_name"] for s in body["sessions"]} == {"Biology 9"}


def test_dashboard_summary(client, seeded):
    _login(client, _user(seeded, "sana.rahim@brightminds.test"))
    r = client.get("/api/tutor/dashboard", params={"today": "2026-11-04"})
    assert r.status_code == 200
    b = r.json()
    assert b["sessions_today"] == 2  # Wed 4 Nov: Chem 2 (11:00) and Physics 7 (14:00)
    assert b["sessions_this_week"] == 7
    assert b["active_classes"] == 3
    assert b["active_students"] == 8  # Hira left Chem 2 but is still in Math 101; Fatima is in Physics 7
    assert b["next_session"]["class_name"] == "Chem 2" and b["next_session"]["date"] == "2026-11-04"


# ---- Day 3 edge cases (S1-13) ----
from datetime import datetime, timedelta, timezone  # noqa: E402


def _set_old_token(client, user, idle_minutes):
    last = datetime.now(timezone.utc) - timedelta(minutes=idle_minutes)
    client.cookies.set(get_settings().cookie_name, create_session_token(user.id, now=last, issued_at=last))


@pytest.mark.parametrize("path", ["/api/tutor/schedule", "/api/tutor/dashboard", "/api/tutor/sessions/1"])
def test_idle_timeout_on_every_tutor_route(client, seeded, path):
    sana = _user(seeded, "sana.rahim@brightminds.test")
    _set_old_token(client, sana, 31)
    r = client.get(path)
    assert r.status_code == 401 and r.json()["error"]["code"] == "session_expired"


def test_tutor_route_refreshes_session_cookie(client, seeded):
    sana = _user(seeded, "sana.rahim@brightminds.test")
    _set_old_token(client, sana, 29)
    r = client.get("/api/tutor/schedule")
    assert r.status_code == 200 and "tutomax_session" in r.headers.get("set-cookie", "")


def test_garbage_cookie_is_401(client, seeded):
    client.cookies.set(get_settings().cookie_name, "not.a.token")
    assert client.get("/api/tutor/dashboard").status_code == 401


def test_disabled_tutor_is_refused(client, seeded):
    sana = _user(seeded, "sana.rahim@brightminds.test")
    sana.is_active = False
    seeded.commit()
    r = _login(client, sana).get("/api/tutor/schedule")
    assert r.status_code == 403 and r.json()["error"]["code"] == "account_disabled"


def test_cancelled_session_listed_but_not_counted(client, seeded):
    sana = _user(seeded, "sana.rahim@brightminds.test")
    chem = _session_of(seeded, "CHEM-2", date(2026, 11, 4))
    chem.status = "cancelled"
    seeded.commit()
    _login(client, sana)
    sched = client.get("/api/tutor/schedule", params={"week_start": "2026-11-02"}).json()
    row = next(s for s in sched["sessions"] if s["id"] == chem.id)
    assert row["status"] == "cancelled" and len(sched["sessions"]) == 7
    dash = client.get("/api/tutor/dashboard", params={"today": "2026-11-04"}).json()
    assert dash["sessions_today"] == 1 and dash["sessions_this_week"] == 6
    assert dash["next_session"]["class_name"] == "Physics 7"  # cancelled Chem 2 is skipped
    detail = client.get(f"/api/tutor/sessions/{chem.id}")
    assert detail.status_code == 200 and detail.json()["status"] == "cancelled"


def test_inactive_class_hidden_from_schedule_and_counts(client, seeded):
    sana = _user(seeded, "sana.rahim@brightminds.test")
    phys = seeded.scalar(select(Class).where(Class.code == "PHYS-7"))
    phys.is_active = False
    seeded.commit()
    s = _session_of(seeded, "PHYS-7", date(2026, 11, 4))
    _login(client, sana)
    sched = client.get("/api/tutor/schedule", params={"week_start": "2026-11-02"}).json()
    assert "Physics 7" not in {x["class_name"] for x in sched["sessions"]}
    dash = client.get("/api/tutor/dashboard", params={"today": "2026-11-04"}).json()
    assert dash["active_classes"] == 2 and dash["sessions_today"] == 1
    detail = client.get(f"/api/tutor/sessions/{s.id}")  # history still opens, flagged inactive
    assert detail.status_code == 200 and detail.json()["class_active"] is False


def test_session_with_no_enrollments_has_empty_roster(client, seeded):
    sana = _user(seeded, "sana.rahim@brightminds.test")
    chem = seeded.scalar(select(Class).where(Class.code == "CHEM-2"))
    for e in list(chem.enrollments):
        seeded.delete(e)
    seeded.commit()
    seeded.expire_all()  # the test shares one DB session with the app; drop the cached roster
    s = _session_of(seeded, "CHEM-2", date(2026, 11, 4))
    r = _login(client, sana).get(f"/api/tutor/sessions/{s.id}")
    assert r.status_code == 200 and r.json()["roster"] == []


def test_every_tutor_endpoint_has_403_for_each_other_role(client, seeded):
    for email in ("admin@brightminds.test", "zain.malik@brightminds.test"):
        client.cookies.clear()
        _login(client, _user(seeded, email))
        for path in ("/api/tutor/schedule", "/api/tutor/dashboard", "/api/tutor/sessions/1"):
            assert client.get(path).status_code == 403
