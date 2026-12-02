"""S2-09, tutor subjects and the weekly schedule that creates sessions (contract 12.3, FR-2.2, 2.3)."""
from datetime import date, time, timedelta

import pytest

from app.admin.schedule import HORIZON_DAYS, sync_sessions
from app.models import Attendance, Class, ClassSession, TutorSubject
from test_admin_classes import CLASSES, TODAY, body, code, create, d, fields, world  # noqa: F401  (fixture)
from test_auth_api import login


def slot(offset: int, start="16:00", end="17:00") -> dict:
    """A slot on the weekday that falls `offset` days from today."""
    return {"weekday": (TODAY + timedelta(days=offset)).weekday(), "start": start, "end": end}


@pytest.fixture()
def made(client, world):
    """A class that began 30 days ago and ends in 20 days."""
    return create(client, world["mine"]["tutor"], end_date=d(20)).json()


def put(client, made, slots):
    return client.put(f"{CLASSES}/{made['id']}/schedule", json={"slots": slots})


def sessions(db, class_id):
    db.expire_all()
    rows = db.query(ClassSession).filter_by(class_id=class_id).order_by(ClassSession.session_date,
                                                                        ClassSession.start_time)
    return [((s.session_date - TODAY).days, s.start_time.strftime("%H:%M"), s.end_time.strftime("%H:%M"))
            for s in rows]


def add_session(db, class_id, offset, start=16, status="scheduled"):
    s = ClassSession(class_id=class_id, session_date=TODAY + timedelta(days=offset), start_time=time(start),
                     end_time=time(start + 1), status=status)
    db.add(s)
    db.commit()
    return s.id


def mark(db, session_id, world):
    zain, tutor = world["mine"]["zain"], world["mine"]["tutor"]
    from app.models import Enrollment
    e = Enrollment(class_id=db.get(ClassSession, session_id).class_id, student_user_id=zain.id,
                   start_date=TODAY - timedelta(days=30))
    db.add(e)
    db.flush()
    db.add(Attendance(session_id=session_id, student_user_id=zain.id, enrollment_id=e.id, status="present",
                      marked_by_user_id=tutor.id))
    db.commit()


def test_a_new_schedule_creates_sessions_from_today_to_the_end_date_only(client, db_session, made):
    r = put(client, made, [slot(2, "10:00", "11:00"), slot(0)])
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["sessions_changed"] == {"created": 6, "updated": 0, "removed": 0, "kept": 0}
    assert out["schedule"] == sorted([slot(0), slot(2, "10:00", "11:00")], key=lambda s: (s["weekday"], s["start"]))
    assert sessions(db_session, made["id"]) == [(n, "10:00", "11:00") if n % 7 == 2 else (n, "16:00", "17:00")
                                                for n in (0, 2, 7, 9, 14, 16)]
    # saving the same schedule again changes nothing (today's session counts as kept)
    again = put(client, made, out["schedule"]).json()["sessions_changed"]
    assert again == {"created": 0, "updated": 0, "removed": 0, "kept": 1}
    assert client.get(f"{CLASSES}/{made['id']}").json()["schedule"] == out["schedule"]


def test_a_class_that_starts_later_begins_at_its_start_date(client, db_session, world):
    cls = create(client, world["mine"]["tutor"], start_date=d(7), end_date=d(14)).json()
    assert put(client, cls, [slot(0)]).json()["sessions_changed"]["created"] == 2
    assert [s[0] for s in sessions(db_session, cls["id"])] == [7, 14]


def test_without_an_end_date_sessions_stop_at_the_horizon(client, db_session, world):
    cls = create(client, world["mine"]["tutor"], end_date=None).json()
    assert put(client, cls, [slot(0)]).json()["sessions_changed"]["created"] == HORIZON_DAYS // 7 + 1
    assert sessions(db_session, cls["id"])[-1][0] == HORIZON_DAYS


def test_past_today_marked_and_cancelled_sessions_are_never_changed(client, db_session, world, made):
    class_id = made["id"]
    add_session(db_session, class_id, -7)
    today = add_session(db_session, class_id, 0, start=9)
    marked = add_session(db_session, class_id, 7)
    add_session(db_session, class_id, 14, status="cancelled")
    add_session(db_session, class_id, 9)  # unmarked, scheduled, future: may go
    mark(db_session, marked, world)
    # new slots: other times on the same weekday, so nothing old matches
    r = put(client, made, [slot(0, "18:00", "19:00")])
    assert r.json()["sessions_changed"] == {"created": 2, "updated": 0, "removed": 1, "kept": 3}
    assert sessions(db_session, class_id) == [
        (-7, "16:00", "17:00"), (0, "09:00", "10:00"), (7, "16:00", "17:00"), (7, "18:00", "19:00"),
        (14, "16:00", "17:00"), (14, "18:00", "19:00")]
    assert db_session.get(ClassSession, today) and db_session.query(Attendance).one().session_id == marked
    # clearing the schedule removes only what may go
    assert put(client, made, []).json()["sessions_changed"] == {"created": 0, "updated": 0, "removed": 2, "kept": 3}
    assert [s[0] for s in sessions(db_session, class_id)] == [-7, 0, 7, 14]


def test_no_new_session_runs_into_a_kept_one(client, db_session, world, made):
    mark(db_session, add_session(db_session, made["id"], 7), world)  # 16:00 to 17:00
    add_session(db_session, made["id"], 14, status="cancelled")
    r = put(client, made, [slot(0, "16:30", "17:30")])
    assert r.json()["sessions_changed"]["created"] == 1  # today only: days 7 and 14 are taken
    assert [(s[0], s[1]) for s in sessions(db_session, made["id"])] == [(0, "16:30"), (7, "16:00"), (14, "16:00")]


def test_a_new_end_time_updates_the_same_future_session(client, db_session, made):
    put(client, made, [slot(1)])
    before = {s.id: s.session_date for s in db_session.query(ClassSession)}
    r = put(client, made, [slot(1, "16:00", "17:30")])
    assert r.json()["sessions_changed"] == {"created": 0, "updated": 3, "removed": 0, "kept": 0}
    db_session.expire_all()
    assert {s.id: s.session_date for s in db_session.query(ClassSession)} == before
    assert {s[2] for s in sessions(db_session, made["id"])} == {"17:30"}


def test_a_removed_sessions_id_is_not_given_to_a_new_one(client, db_session, made):
    put(client, made, [slot(1)])
    old = {s.id for s in db_session.query(ClassSession)}
    put(client, made, [slot(2)])
    db_session.expire_all()
    assert not old & {s.id for s in db_session.query(ClassSession)}


@pytest.mark.parametrize("slots,field", [
    ([{"weekday": 7, "start": "10:00", "end": "11:00"}], "slots.0.weekday"),
    ([{"weekday": "1", "start": "10:00", "end": "11:00"}], "slots.0.weekday"),
    ([{"weekday": 1, "start": "9:00", "end": "11:00"}], "slots.0.start"),
    ([{"weekday": 1, "start": "10:00", "end": "24:00"}], "slots.0.end"),
    ([{"weekday": 1, "start": "10:00", "end": "10:00"}], "slots.0.end"),
    ([{"weekday": 1, "start": "10:00"}], "slots.0.end"),
    ([{"weekday": 1, "start": "10:00", "end": "11:00"}, {"weekday": 1, "start": "10:30", "end": "12:00"}],
     "slots.1.start"),
    ([{"weekday": 1, "start": "10:00", "end": "11:00"}] * 2, "slots.1.start"),
    ([{"weekday": 1, "start": "10:00", "end": "11:00"}] * 22, "slots"),
])
def test_bad_slots_are_422_and_change_nothing(client, db_session, made, slots, field):
    r = put(client, made, slots)
    assert r.status_code == 422 and field in fields(r), r.text
    assert db_session.query(ClassSession).count() == 0 and db_session.get(Class, made["id"]).schedule == "[]"


def test_back_to_back_slots_are_allowed(client, made):
    assert put(client, made, [slot(1, "10:00", "11:00"), slot(1, "11:00", "12:00")]).status_code == 200


def test_deactivated_class_other_academy_and_other_roles(client, db_session, world, made):
    login(client, "admin@other.test")
    r = put(client, made, [slot(1)])
    assert r.status_code == 404 and code(r) == "not_found"
    for who in ("tutor@mine.test", "zain@mine.test"):
        login(client, who)
        assert put(client, made, [slot(1)]).status_code == 403
    client.cookies.clear()
    assert put(client, made, [slot(1)]).status_code == 401
    login(client, "admin@mine.test")
    client.post(f"{CLASSES}/{made['id']}/deactivate")
    r = put(client, made, [slot(1)])
    assert r.status_code == 409 and code(r) == "class_inactive"
    assert db_session.query(ClassSession).count() == 0


def test_the_tutor_sees_todays_session_in_my_schedule(client, world, made):
    put(client, made, [slot(0)])
    login(client, "tutor@mine.test")
    week = client.get("/api/tutor/schedule").json()["sessions"]
    assert [(s["class_name"], s["date"], s["start_time"]) for s in week] == [("Physics 201", d(0), "16:00")]


def test_new_class_dates_move_the_future_sessions(client, db_session, world, made):
    put(client, made, [slot(1)])
    url, tutor = f"{CLASSES}/{made['id']}", world["mine"]["tutor"]
    assert client.put(url, json=body(tutor, end_date=d(8))).status_code == 200
    assert [s[0] for s in sessions(db_session, made["id"])] == [1, 8]
    assert client.put(url, json=body(tutor, end_date=d(22))).status_code == 200
    assert [s[0] for s in sessions(db_session, made["id"])] == [1, 8, 15, 22]
    # a marked session still blocks an end date before it
    mark(db_session, db_session.query(ClassSession).filter_by(session_date=TODAY + timedelta(days=15)).one().id, world)
    r = client.put(url, json=body(tutor, end_date=d(10)))
    assert r.status_code == 422 and d(15) in fields(r)["end_date"]
    assert [s[0] for s in sessions(db_session, made["id"])] == [1, 8, 15, 22]


def test_sync_on_a_past_class_creates_nothing(db_session, client, world):
    cls = create(client, world["mine"]["tutor"], end_date=d(-1)).json()
    row = db_session.get(Class, cls["id"])
    row.schedule = Class.dump_schedule([slot(0)])
    assert sync_sessions(db_session, row, date.today())["created"] == 0


# --- tutor subjects ---

def subjects(client, tutor_id, names):
    return client.put(f"/api/admin/tutors/{tutor_id}/subjects", json={"subjects": names})


def test_subjects_are_replaced_trimmed_merged_and_listed(client, db_session, world):
    tutor = world["mine"]["tutor"]
    r = subjects(client, tutor.id, [" Physics ", "mathematics", "PHYSICS"])
    assert r.status_code == 200, r.text
    assert r.json()["id"] == tutor.id and r.json()["subjects"] == ["mathematics", "Physics"]
    listed = {t["id"]: t["subjects"] for t in client.get("/api/admin/tutors").json()["tutors"]}
    assert listed == {tutor.id: ["mathematics", "Physics"], world["mine"]["second"].id: []}
    assert subjects(client, tutor.id, ["Physics", "Chemistry"]).json()["subjects"] == ["Chemistry", "Physics"]
    assert subjects(client, tutor.id, []).json()["subjects"] == []
    assert db_session.query(TutorSubject).count() == 0


@pytest.mark.parametrize("names", [[" "], ["x" * 121], [f"S{i}" for i in range(21)], "Physics", [5]])
def test_bad_subjects_are_422_and_keep_the_old_list(client, db_session, world, names):
    tutor = world["mine"]["tutor"]
    subjects(client, tutor.id, ["Physics"])
    assert subjects(client, tutor.id, names).status_code == 422
    assert [s.name for s in db_session.query(TutorSubject)] == ["Physics"]


def test_subjects_only_for_usable_tutors_of_my_academy_by_the_admin(client, db_session, world):
    mine, other = world["mine"], world["other"]
    for person in (other["tutor"], mine["zain"], mine["admin"]):
        r = subjects(client, person.id, ["Physics"])
        assert r.status_code == 404 and code(r) == "not_found"
    assert subjects(client, 2**31, ["Physics"]).status_code == 422
    login(client, "tutor@mine.test")
    assert subjects(client, mine["tutor"].id, ["Physics"]).status_code == 403
    client.cookies.clear()
    assert subjects(client, mine["tutor"].id, ["Physics"]).status_code == 401
    assert db_session.query(TutorSubject).count() == 0
