"""S2-09, classes and tutor assignment (contract 12.3, FR-2.1, 2.3, 2.7)."""
from datetime import date, time, timedelta

import pytest

from app.models import Academy, Class, ClassSession, Enrollment, Role, User, UserStatus
from test_auth_api import login, make_user

TODAY = date.today()
CLASSES = "/api/admin/classes"


def d(offset: int) -> str:
    return (TODAY + timedelta(days=offset)).isoformat()


def add_user(db, academy, email, role, **changes):
    u = make_user(db, email=email, role=role)
    u.academy_id, u.full_name = academy.id, email.split("@")[0].title()
    for key, value in changes.items():
        setattr(u, key, value)
    db.commit()
    return u


@pytest.fixture()
def world(client, db_session):
    out = {}
    for key, domain in (("mine", "mine.test"), ("other", "other.test")):
        academy = Academy(name=f"{key} academy")
        db_session.add(academy)
        db_session.commit()
        users = {n: add_user(db_session, academy, f"{n}@{domain}", r) for n, r in
                 (("admin", Role.ACADEMY_ADMIN), ("tutor", Role.TUTOR), ("second", Role.TUTOR),
                  ("zain", Role.STUDENT))}
        out[key] = {"academy": academy, **users}
    assert login(client, "admin@mine.test").status_code == 200
    return out


def body(tutor: User, **over) -> dict:
    return {"name": "Physics 201", "subject": "Physics", "code": "PHY-201", "room": "Room 4",
            "start_date": d(-30), "end_date": d(90), "tutor_user_id": tutor.id, **over}


def create(client, tutor, **over):
    return client.post(CLASSES, json=body(tutor, **over))


def code(r):
    return r.json()["error"]["code"]


def fields(r):
    return r.json()["error"]["fields"]


def test_create_list_and_read(client, world):
    tutor = world["mine"]["tutor"]
    r = create(client, tutor, name="  Physics 201 ", room="  ")
    assert r.status_code == 201, r.text
    made = r.json()
    assert made == {"id": made["id"], "name": "Physics 201", "subject": "Physics", "code": "PHY-201", "room": None,
                    "start_date": d(-30), "end_date": d(90), "is_active": True,
                    "tutor": {"id": tutor.id, "full_name": "Tutor"}, "schedule": [], "enrolled_count": 0}
    assert create(client, tutor, name="algebra", code="ALG", end_date=None).status_code == 201
    assert [c["name"] for c in client.get(CLASSES).json()["classes"]] == ["algebra", "Physics 201"]
    assert client.get(f"{CLASSES}/{made['id']}").json() == made


@pytest.mark.parametrize("change,field", [
    ({"name": "  "}, "name"), ({"subject": ""}, "subject"), ({"code": ""}, "code"), ({"name": "x" * 121}, "name"),
    ({"code": "x" * 31}, "code"), ({"room": "x" * 61}, "room"), ({"start_date": None}, "start_date"),
    ({"start_date": 1760000000}, "start_date"), ({"start_date": "1999-12-31"}, "start_date"),
    ({"end_date": "2101-01-01"}, "end_date"), ({"end_date": d(-31)}, "end_date"),
    ({"tutor_user_id": "2"}, "tutor_user_id"), ({"tutor_user_id": 0}, "tutor_user_id"),
    ({"tutor_user_id": 10**20}, "tutor_user_id"),
])
def test_bad_fields_are_422_and_create_nothing(client, db_session, world, change, field):
    r = create(client, world["mine"]["tutor"], **change)
    assert r.status_code == 422 and field in fields(r), r.text
    assert db_session.query(Class).count() == 0


def test_code_is_unique_in_the_academy_only(client, world):
    mine, other = world["mine"], world["other"]
    first = create(client, mine["tutor"]).json()
    r = create(client, mine["tutor"], code=" phy-201 ")
    assert r.status_code == 409 and code(r) == "class_code_exists" and "code" in fields(r)
    second = create(client, mine["tutor"], code="PHY-202").json()
    r = client.put(f"{CLASSES}/{second['id']}", json=body(mine["tutor"], code=first["code"]))
    assert r.status_code == 409
    # keeping its own code while editing is fine
    assert client.put(f"{CLASSES}/{first['id']}", json=body(mine["tutor"], name="New name")).status_code == 200
    login(client, "admin@other.test")
    assert create(client, other["tutor"]).status_code == 201


def test_only_usable_tutors_of_my_academy_are_listed_and_assignable(client, db_session, world):
    mine, academy = world["mine"], world["mine"]["academy"]
    bad = [add_user(db_session, academy, f"{n}@mine.test", Role.TUTOR, **c) for n, c in
           (("pending", {"status": UserStatus.PENDING}), ("nocode", {"email_verified": False}),
            ("off", {"is_active": False}))]
    mine["second"].linkedin_url = "https://www.linkedin.com/in/example-second"
    db_session.commit()
    rows = client.get("/api/admin/tutors").json()["tutors"]
    assert [t["full_name"] for t in rows] == ["Second", "Tutor"]
    assert rows[0] == {"id": mine["second"].id, "full_name": "Second", "email": "second@mine.test", "subjects": [],
                       "linkedin_url": "https://www.linkedin.com/in/example-second"}
    made = create(client, mine["tutor"]).json()
    for person in (*bad, mine["zain"], mine["admin"], world["other"]["tutor"]):
        for r in (create(client, person, code="NEW"),
                  client.put(f"{CLASSES}/{made['id']}", json=body(person)),
                  client.put(f"{CLASSES}/{made['id']}/tutor", json={"tutor_user_id": person.id})):
            assert r.status_code == 404 and code(r) == "not_found", (person.email, r.text)
    assert db_session.query(Class).count() == 1
    assert client.get(f"{CLASSES}/{made['id']}").json()["tutor"]["id"] == mine["tutor"].id


def test_another_academys_class_is_404_and_never_listed(client, db_session, world):
    login(client, "admin@other.test")
    theirs = create(client, world["other"]["tutor"]).json()
    login(client, "admin@mine.test")
    url = f"{CLASSES}/{theirs['id']}"
    tutor = world["mine"]["tutor"]
    for r in (client.get(url), client.put(url, json=body(tutor)), client.post(f"{url}/deactivate"),
              client.put(f"{url}/tutor", json={"tutor_user_id": tutor.id}), client.get(f"{CLASSES}/999")):
        assert r.status_code == 404 and code(r) == "not_found", r.text
    assert client.get(CLASSES).json() == {"classes": []}
    row = db_session.get(Class, theirs["id"])
    assert row.is_active and row.tutor_user_id == world["other"]["tutor"].id and row.name == "Physics 201"
    assert client.get(f"{CLASSES}/{2**31}").status_code == 422


@pytest.mark.parametrize("who", ["tutor@mine.test", "zain@mine.test", None])
def test_only_the_academy_admin(client, db_session, world, who):
    made = create(client, world["mine"]["tutor"]).json()
    client.cookies.clear()
    if who:
        login(client, who)
    url, tutor = f"{CLASSES}/{made['id']}", world["mine"]["tutor"]
    for r in (client.get("/api/admin/tutors"), client.get(CLASSES), client.get(url),
              create(client, tutor, code="NEW"), client.put(url, json=body(tutor, name="Changed")),
              client.put(f"{url}/tutor", json={"tutor_user_id": tutor.id}), client.post(f"{url}/deactivate")):
        assert r.status_code == (403 if who else 401)
    row = db_session.get(Class, made["id"])
    assert row.is_active and row.name == "Physics 201" and db_session.query(Class).count() == 1


def test_assign_another_tutor_moves_the_class_to_their_portal(client, world):
    mine = world["mine"]
    made = create(client, mine["tutor"]).json()
    r = client.put(f"{CLASSES}/{made['id']}/tutor", json={"tutor_user_id": mine["second"].id})
    assert r.status_code == 200 and r.json()["tutor"] == {"id": mine["second"].id, "full_name": "Second"}
    for who, expected in (("second@mine.test", 1), ("tutor@mine.test", 0)):
        login(client, who)
        assert client.get("/api/tutor/dashboard").json()["active_classes"] == expected


def test_a_deactivated_current_tutor_does_not_block_other_edits(client, db_session, world):
    mine = world["mine"]
    made = create(client, mine["tutor"]).json()
    mine["tutor"].is_active = False
    db_session.commit()
    r = client.put(f"{CLASSES}/{made['id']}", json=body(mine["tutor"], room="Lab"))
    assert r.status_code == 200 and r.json()["room"] == "Lab"


def test_new_class_shows_on_the_dashboard_and_takes_enrollments(client, world):
    mine = world["mine"]
    made = create(client, mine["tutor"]).json()
    r = client.post("/api/admin/enrollments", json={
        "class_id": made["id"], "student_user_id": mine["zain"].id, "start_date": d(-1)})
    assert r.status_code == 201, r.text
    assert client.get(f"{CLASSES}/{made['id']}").json()["enrolled_count"] == 1
    dash = client.get("/api/admin/dashboard").json()
    assert (dash["active_classes"], dash["enrolled_students"]) == (1, 1)


def history(db, class_id, student):
    """An enrollment from day -10 to day 20 and a session on day -20."""
    db.add(Enrollment(class_id=class_id, student_user_id=student.id, start_date=TODAY - timedelta(days=10),
                      end_date=TODAY + timedelta(days=20)))
    db.add(ClassSession(class_id=class_id, session_date=TODAY - timedelta(days=20), start_time=time(9),
                        end_time=time(10)))
    db.commit()


def test_new_dates_must_keep_enrollments_and_sessions_inside(client, db_session, world):
    tutor = world["mine"]["tutor"]
    made = create(client, tutor).json()
    history(db_session, made["id"], world["mine"]["zain"])
    url = f"{CLASSES}/{made['id']}"
    r = client.put(url, json=body(tutor, start_date=d(-19)))
    assert r.status_code == 422 and d(-20) in fields(r)["start_date"]
    r = client.put(url, json=body(tutor, end_date=d(19)))
    assert r.status_code == 422 and d(20) in fields(r)["end_date"]
    assert client.get(url).json()["start_date"] == d(-30)
    # exactly on the first and last record is fine
    assert client.put(url, json=body(tutor, start_date=d(-20), end_date=d(20))).status_code == 200


def test_an_open_enrollment_limits_the_end_date_by_its_start(client, db_session, world):
    tutor = world["mine"]["tutor"]
    made = create(client, tutor, end_date=None).json()
    db_session.add(Enrollment(class_id=made["id"], student_user_id=world["mine"]["zain"].id,
                              start_date=TODAY + timedelta(days=5)))
    db_session.commit()
    url = f"{CLASSES}/{made['id']}"
    assert client.put(url, json=body(tutor, end_date=d(4))).status_code == 422
    assert client.put(url, json=body(tutor, end_date=d(5))).status_code == 200


def test_deactivate_keeps_history_and_closes_the_class(client, db_session, world):
    mine = world["mine"]
    made = create(client, mine["tutor"]).json()
    history(db_session, made["id"], mine["zain"])
    url = f"{CLASSES}/{made['id']}"
    for _ in range(2):  # asking twice is not an error
        r = client.post(f"{url}/deactivate")
        assert r.status_code == 200 and r.json()["is_active"] is False
    assert db_session.query(Enrollment).count() == 1 and db_session.query(ClassSession).count() == 1
    assert [c["is_active"] for c in client.get(CLASSES).json()["classes"]] == [False]
    for r in (client.put(url, json=body(mine["tutor"])),
              client.put(f"{url}/tutor", json={"tutor_user_id": mine["second"].id}),
              client.post("/api/admin/enrollments", json={
                  "class_id": made["id"], "student_user_id": mine["zain"].id, "start_date": d(30)})):
        assert r.status_code == 409 and code(r) == "class_inactive", r.text
    assert client.get("/api/admin/dashboard").json()["active_classes"] == 0
