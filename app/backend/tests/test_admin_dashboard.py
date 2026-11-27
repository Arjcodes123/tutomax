"""S2-10: GET /api/admin/dashboard (contract 12.1). Real counts, own academy only (NFR-9), and the new-academy zeros."""
from datetime import date, timedelta

import pytest

from app.models import Academy, Class, Enrollment, Role, UserStatus
from test_auth_api import login, make_user

TODAY = date.today()
URL = "/api/admin/dashboard"
EMPTY = {"active_classes": 0, "enrolled_students": 0, "pending_join_requests": 0}


def add_user(db, academy, email, role, **changes):
    u = make_user(db, email=email, role=role)
    u.academy_id = academy.id
    for key, value in changes.items():
        setattr(u, key, value)
    db.commit()
    return u


def add_class(db, academy, tutor, code, **changes):
    c = Class(academy_id=academy.id, tutor_user_id=tutor.id, name=code, subject=code, code=code,
              start_date=TODAY - timedelta(days=60), end_date=TODAY + timedelta(days=60))
    for key, value in changes.items():
        setattr(c, key, value)
    db.add(c)
    db.commit()
    return c


def enroll(db, cls, student, start=-10, end=None):
    db.add(Enrollment(class_id=cls.id, student_user_id=student.id, start_date=TODAY + timedelta(days=start),
                      end_date=None if end is None else TODAY + timedelta(days=end)))
    db.commit()


@pytest.fixture()
def academies(db_session):
    out = []
    for name, domain in (("Mine Academy", "mine.test"), ("Other Academy", "other.test")):
        academy = Academy(name=name)
        db_session.add(academy)
        db_session.commit()
        add_user(db_session, academy, f"admin@{domain}", Role.ACADEMY_ADMIN)
        out.append(academy)
    return out


def get_as(client, email):
    client.cookies.clear()
    assert login(client, email).status_code == 200
    return client.get(URL)


def test_new_academy_has_only_zeros(client, academies):
    r = get_as(client, "admin@mine.test")
    assert r.status_code == 200
    assert r.json() == {"academy_name": "Mine Academy", **EMPTY}


def test_counts_follow_the_contract_definitions(client, db_session, academies):
    mine, _ = academies
    tutor = add_user(db_session, mine, "t@mine.test", Role.TUTOR)
    a, b = add_class(db_session, mine, tutor, "A"), add_class(db_session, mine, tutor, "B")
    off = add_class(db_session, mine, tutor, "OFF", is_active=False)
    s = {n: add_user(db_session, mine, f"{n}@mine.test", Role.STUDENT)
         for n in ("two", "first", "last", "ended", "future", "off")}
    enroll(db_session, a, s["two"])  # two classes, counted once
    enroll(db_session, b, s["two"])
    enroll(db_session, a, s["first"], start=0)  # starts today: counted
    enroll(db_session, a, s["last"], end=0)  # ends today: counted
    enroll(db_session, a, s["ended"], start=-20, end=-1)  # ended yesterday
    enroll(db_session, a, s["future"], start=1)  # starts tomorrow
    enroll(db_session, off, s["off"])  # deactivated class
    add_user(db_session, mine, "wait@mine.test", Role.TUTOR, status=UserStatus.PENDING)
    # not join requests: code not entered, deactivated
    add_user(db_session, mine, "nocode@mine.test", Role.TUTOR, status=UserStatus.PENDING, email_verified=False)
    add_user(db_session, mine, "gone@mine.test", Role.TUTOR, status=UserStatus.PENDING, is_active=False)
    assert get_as(client, "admin@mine.test").json() == {
        "academy_name": "Mine Academy", "active_classes": 2, "enrolled_students": 3, "pending_join_requests": 1}


def test_another_academys_data_is_never_counted(client, db_session, academies):
    mine, other = academies
    tutor = add_user(db_session, other, "t@other.test", Role.TUTOR)
    cls = add_class(db_session, other, tutor, "X")
    enroll(db_session, cls, add_user(db_session, other, "s@other.test", Role.STUDENT))
    # a broken row (another academy's student in my class) is not counted in either academy
    my_tutor = add_user(db_session, mine, "t@mine.test", Role.TUTOR)
    my_class = add_class(db_session, mine, my_tutor, "X")
    enroll(db_session, my_class, add_user(db_session, other, "stray@other.test", Role.STUDENT))
    add_user(db_session, other, "w@other.test", Role.TUTOR, status=UserStatus.PENDING)

    assert get_as(client, "admin@mine.test").json() == {"academy_name": "Mine Academy", **EMPTY, "active_classes": 1}
    assert get_as(client, "admin@other.test").json() == {
        "academy_name": "Other Academy", "active_classes": 1, "enrolled_students": 1, "pending_join_requests": 1}
    # nothing in the request can choose an academy
    client.cookies.clear()
    login(client, "admin@mine.test")
    assert client.get(URL, params={"academy_id": other.id}).json()["academy_name"] == "Mine Academy"


@pytest.mark.parametrize("role", [Role.TUTOR, Role.STUDENT, Role.PARENT, Role.PLATFORM_ADMIN])
def test_other_roles_get_403(client, db_session, academies, role):
    make_user(db_session, email="x@mine.test", role=role)
    r = get_as(client, "x@mine.test")
    assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"


def test_signed_out_401_and_suspended_403(client, db_session, academies):
    assert client.get(URL).status_code == 401
    mine, _ = academies
    assert get_as(client, "admin@mine.test").status_code == 200
    mine.is_active = False
    db_session.commit()
    r = client.get(URL)
    assert r.status_code == 403 and r.json()["error"]["code"] == "academy_suspended"
