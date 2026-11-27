"""S2-09, ARJ's part: student picker, enrollment and transfer inside one academy (FR-2.4, 2.5, 2.7, 2.8)."""
from datetime import date, time, timedelta

import pytest

from app.models import Academy, Attendance, Class, ClassSession, Enrollment, Role, User, UserStatus
from test_auth_api import login, make_user

TODAY = date.today()
START, END = TODAY - timedelta(days=60), TODAY + timedelta(days=90)


def d(offset: int) -> str:
    return (TODAY + timedelta(days=offset)).isoformat()


@pytest.fixture()
def world(client, db_session):
    """Own academy with two classes and a student; a second academy with the same."""
    out = {}
    for key, domain in (("mine", "horizon.test"), ("other", "other.test")):
        academy = Academy(name=f"{key} academy")
        db_session.add(academy)
        db_session.commit()
        users = {}
        for name, role in (("admin", Role.ACADEMY_ADMIN), ("tutor", Role.TUTOR), ("zain", Role.STUDENT)):
            u = make_user(db_session, email=f"{name}@{domain}", role=role)
            u.academy_id, u.full_name = academy.id, name.title()
            users[name] = u
        classes = {}
        for code in ("MATH", "CHEM"):
            c = Class(academy_id=academy.id, tutor_user_id=users["tutor"].id, name=code.title(), subject=code,
                      code=code, start_date=START, end_date=END)
            db_session.add(c)
            classes[code] = c
        db_session.commit()
        out[key] = {"academy": academy, **users, **classes}
    assert login(client, "admin@horizon.test").status_code == 200
    return out


def enroll(client, cls, student, start=d(-30), end=None):
    return client.post("/api/admin/enrollments", json={
        "class_id": cls.id, "student_user_id": student.id, "start_date": start, "end_date": end})


def transfer(client, enrollment_id, new_class, day=d(0)):
    return client.post(f"/api/admin/enrollments/{enrollment_id}/transfer",
                       json={"new_class_id": new_class.id, "transfer_date": day})


def code(r):
    return r.json()["error"]["code"]


def mark(db, world, day: int):
    m = world["mine"]
    e = db.query(Enrollment).filter_by(class_id=m["MATH"].id).one()
    s = ClassSession(class_id=m["MATH"].id, session_date=TODAY + timedelta(days=day), start_time=time(9),
                     end_time=time(10))
    db.add(s)
    db.commit()
    db.add(Attendance(session_id=s.id, student_user_id=m["zain"].id, enrollment_id=e.id, status="present",
                      marked_by_user_id=m["tutor"].id))
    db.commit()


@pytest.mark.parametrize("who", ["tutor@horizon.test", "zain@horizon.test", None])
def test_only_the_academy_admin(client, world, who):
    client.cookies.clear()
    if who:
        login(client, who)
    expected = 403 if who else 401
    m = world["mine"]
    for r in (client.get("/api/admin/students"), client.get("/api/admin/enrollments"),
              enroll(client, m["MATH"], m["zain"]), transfer(client, 1, m["CHEM"])):
        assert r.status_code == expected


def test_student_picker_lists_only_usable_students_of_my_academy(client, db_session, world):
    academy = world["mine"]["academy"]
    for email, changes in (("off@horizon.test", {"is_active": False}), ("new@horizon.test", {"email_verified": False}),
                           ("wait@horizon.test", {"status": UserStatus.PENDING}),
                           ("amna@horizon.test", {"full_name": "amna"})):
        u = make_user(db_session, email=email, role=Role.STUDENT)
        u.academy_id = academy.id
        for key, value in changes.items():
            setattr(u, key, value)
    db_session.commit()
    rows = client.get("/api/admin/students").json()["students"]
    assert [r["email"] for r in rows] == ["amna@horizon.test", "zain@horizon.test"]
    for email in ("off@horizon.test", "new@horizon.test", "wait@horizon.test"):
        u = db_session.query(User).filter_by(email=email).one()
        assert enroll(client, world["mine"]["MATH"], u).status_code == 404


def test_enroll_mid_term_and_list(client, world):
    m = world["mine"]
    r = enroll(client, m["MATH"], m["zain"], start=d(7), end=d(30))
    assert r.status_code == 201, r.text
    row = r.json()
    assert row["status"] == "Upcoming" and row["class_name"] == "Math" and row["student_name"] == "Zain"
    assert (row["start_date"], row["end_date"], row["transferred_from_id"]) == (d(7), d(30), None)
    assert client.get("/api/admin/enrollments").json()["enrollments"] == [row]
    for params in ({"class_id": m["MATH"].id}, {"student_user_id": m["zain"].id}):
        assert client.get("/api/admin/enrollments", params=params).json()["enrollments"] == [row]
    assert client.get("/api/admin/enrollments", params={"class_id": m["CHEM"].id}).json()["enrollments"] == []


def test_other_academy_is_always_404_and_nothing_is_created(client, db_session, world):
    m, o = world["mine"], world["other"]
    for r in (enroll(client, o["MATH"], m["zain"]), enroll(client, m["MATH"], o["zain"]),
              enroll(client, m["MATH"], m["tutor"]),
              client.get("/api/admin/enrollments", params={"class_id": o["MATH"].id}),
              client.get("/api/admin/enrollments", params={"student_user_id": o["zain"].id})):
        assert r.status_code == 404, r.text
    assert db_session.query(Enrollment).count() == 0
    theirs = Enrollment(class_id=o["MATH"].id, student_user_id=o["zain"].id, start_date=START)
    db_session.add(theirs)
    db_session.commit()
    assert transfer(client, theirs.id, m["CHEM"]).status_code == 404
    assert client.get("/api/admin/enrollments").json()["enrollments"] == []
    mine = enroll(client, m["MATH"], m["zain"]).json()
    assert transfer(client, mine["id"], o["CHEM"]).status_code == 404
    assert db_session.query(Enrollment).count() == 2


@pytest.mark.parametrize("start,end,field", [
    (d(0), d(-1), "end_date"), ((START - timedelta(days=1)).isoformat(), None, "start_date"),
    ((END + timedelta(days=1)).isoformat(), None, "start_date"),
    (d(0), (END + timedelta(days=1)).isoformat(), "end_date"), ("30/11/2026", None, "start_date"),
    (1796000000, None, "start_date"), (None, None, "start_date"), ("9999-12-31", None, "start_date")])
def test_enroll_date_validation(client, db_session, world, start, end, field):
    m = world["mine"]
    r = enroll(client, m["MATH"], m["zain"], start=start, end=end)
    assert r.status_code == 422 and field in r.json()["error"]["fields"], r.text
    assert db_session.query(Enrollment).count() == 0


def test_enroll_refuses_overlap_and_inactive_class_but_allows_rejoining(client, db_session, world):
    m = world["mine"]
    assert enroll(client, m["MATH"], m["zain"], start=d(-30), end=d(-10)).status_code == 201
    for start, end in ((d(-30), None), (d(-10), None), (d(-40), d(-30)), (d(-20), d(-15))):
        r = enroll(client, m["MATH"], m["zain"], start=start, end=end)
        assert r.status_code == 409 and code(r) == "enrollment_overlap", (start, end)
    assert enroll(client, m["MATH"], m["zain"], start=d(-9)).status_code == 201
    m["CHEM"].is_active = False
    db_session.commit()
    assert code(enroll(client, m["CHEM"], m["zain"])) == "class_inactive"


def test_transfer_ends_the_old_one_and_keeps_its_attendance(client, db_session, world):
    m = world["mine"]
    old = enroll(client, m["MATH"], m["zain"]).json()
    mark(db_session, world, -5)
    r = transfer(client, old["id"], m["CHEM"], day=d(-5))  # the day of the last mark is allowed
    assert r.status_code == 200, r.text
    ended, created = r.json()["ended"], r.json()["created"]
    assert (ended["end_date"], ended["status"], ended["present_count"]) == (d(-5), "Ended", 1)
    assert (created["class_id"], created["start_date"], created["end_date"]) == (m["CHEM"].id, d(-4), None)
    assert (created["status"], created["present_count"]) == ("Active", 0)
    assert created["transferred_from_id"] == ended["id"] and ended["transferred_to_id"] == created["id"]
    assert db_session.query(Attendance).one().enrollment_id == old["id"]
    again = transfer(client, old["id"], m["CHEM"], day=d(-5))
    assert again.status_code == 409 and code(again) == "already_transferred"
    assert db_session.query(Enrollment).count() == 2
    # and back again later: the NEW enrollment can be transferred
    assert transfer(client, created["id"], m["MATH"], day=d(0)).status_code == 200


def test_transfer_keeps_a_planned_end_date(client, world):
    m = world["mine"]
    old = enroll(client, m["MATH"], m["zain"], end=d(20)).json()
    created = transfer(client, old["id"], m["CHEM"]).json()["created"]
    assert (created["start_date"], created["end_date"]) == (d(1), d(20))


def test_transfer_on_the_last_day_gives_an_open_enrollment(client, world):
    m = world["mine"]
    old = enroll(client, m["MATH"], m["zain"], end=d(0)).json()
    created = transfer(client, old["id"], m["CHEM"]).json()["created"]
    assert (created["start_date"], created["end_date"]) == (d(1), None)


@pytest.mark.parametrize("case", ["before_start", "after_end", "attendance", "same_class", "inactive", "overlap",
                                  "new_class_over", "new_class_later"])
def test_transfer_refusals_change_nothing(client, db_session, world, case):
    m = world["mine"]
    old = enroll(client, m["MATH"], m["zain"], end=d(10)).json()
    target, day = m["CHEM"], d(0)
    if case == "before_start":
        day = d(-31)
    elif case == "after_end":
        day = d(11)
    elif case == "attendance":
        mark(db_session, world, 0)
        day = d(-1)
    elif case == "same_class":
        target = m["MATH"]
    elif case == "inactive":
        target.is_active = False
    elif case == "overlap":
        assert enroll(client, target, m["zain"], start=d(5)).status_code == 201
    elif case == "new_class_over":
        target.end_date = TODAY
    elif case == "new_class_later":
        target.start_date = TODAY + timedelta(days=3)
    db_session.commit()
    before = db_session.query(Enrollment).count()
    r = transfer(client, old["id"], target, day=day)
    expected = {"before_start": (422, "validation_error"), "after_end": (409, "enrollment_ended"),
                "attendance": (409, "attendance_after_date"), "same_class": (422, "validation_error"),
                "inactive": (409, "class_inactive"), "overlap": (409, "enrollment_overlap"),
                "new_class_over": (422, "validation_error"), "new_class_later": (422, "validation_error")}[case]
    assert (r.status_code, code(r)) == expected, r.text
    db_session.expire_all()
    assert db_session.query(Enrollment).count() == before
    assert db_session.get(Enrollment, old["id"]).end_date == TODAY + timedelta(days=10)


def test_tutor_rosters_follow_the_transfer(client, db_session, world):
    m = world["mine"]
    old = enroll(client, m["MATH"], m["zain"]).json()
    transfer(client, old["id"], m["CHEM"], day=d(0))
    sessions = {}
    for key in ("MATH", "CHEM"):
        s = ClassSession(class_id=m[key].id, session_date=TODAY + timedelta(days=3), start_time=time(9),
                         end_time=time(10))
        db_session.add(s)
        sessions[key] = s
    db_session.commit()
    login(client, "tutor@horizon.test")
    roster = {k: client.get(f"/api/tutor/sessions/{s.id}").json()["roster"] for k, s in sessions.items()}
    assert [r["enrollment_status"] for r in roster["MATH"]] == ["Ended"]
    assert [r["enrollment_status"] for r in roster["CHEM"]] == ["Active"]
