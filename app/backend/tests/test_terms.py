"""S2-18: academy terms (contract 15.2, FR-3.4)."""
from datetime import date, timedelta

import pytest

from app.models import Academy, Role, Term, UserStatus
from test_auth_api import login, make_user

TODAY = date.today()


def d(offset: int) -> str:
    return (TODAY + timedelta(days=offset)).isoformat()


@pytest.fixture()
def world(db_session):
    out = {}
    for key in ("mine", "other"):
        academy = Academy(name=f"{key} academy")
        db_session.add(academy)
        db_session.commit()
        for name, role in (("admin", Role.ACADEMY_ADMIN), ("tutor", Role.TUTOR), ("student", Role.STUDENT),
                           ("parent", Role.PARENT)):
            make_user(db_session, email=f"{name}@{key}.test", role=role).academy_id = academy.id
        db_session.commit()
        out[key] = academy
    return out


def sign_in(client, who):
    client.cookies.clear()
    assert login(client, who).status_code == 200


def add(client, name="Term 1", start=d(-30), end=d(30)):
    return client.post("/api/admin/terms", json={"name": name, "start_date": start, "end_date": end})


def code(r):
    return r.json()["error"]["code"]


def test_create_and_list_newest_first_with_the_current_one(client, world):
    sign_in(client, "admin@mine.test")
    r = add(client, name="  Term 1 ")
    assert r.status_code == 201, r.text
    assert r.json() == {"id": r.json()["id"], "name": "Term 1", "start_date": d(-30), "end_date": d(30),
                        "is_current": True}
    assert add(client, "Term 2", d(31), d(90)).json()["is_current"] is False  # the next day is allowed
    assert add(client, "Old term", d(-90), d(-31)).status_code == 201
    for who in ("admin", "tutor", "student", "parent"):
        sign_in(client, f"{who}@mine.test")
        terms = client.get("/api/terms").json()["terms"]
        assert [t["name"] for t in terms] == ["Term 2", "Term 1", "Old term"], who
        assert [t["is_current"] for t in terms] == [False, True, False]


@pytest.mark.parametrize("start,end", [(30, 60), (-60, -30), (0, 1), (-60, 60)])
def test_overlapping_dates_are_refused(client, db_session, world, start, end):
    sign_in(client, "admin@mine.test")
    assert add(client).status_code == 201
    r = add(client, "Term 2", d(start), d(end))
    assert r.status_code == 409 and code(r) == "term_overlap" and "Term 1" in r.json()["error"]["message"]
    assert db_session.query(Term).count() == 1


def test_name_is_unique_in_the_academy_only(client, world):
    sign_in(client, "admin@mine.test")
    assert add(client).status_code == 201
    r = add(client, "TERM 1", d(100), d(120))
    assert r.status_code == 409 and code(r) == "term_exists" and "name" in r.json()["error"]["fields"]
    sign_in(client, "admin@other.test")
    assert client.get("/api/terms").json() == {"terms": []}
    assert add(client).status_code == 201  # same name and dates in another academy


def test_a_one_day_term_is_fine_and_bad_input_is_422(client, world):
    sign_in(client, "admin@mine.test")
    assert add(client, "One day", d(200), d(200)).status_code == 201
    r = add(client, start=d(5), end=d(4))
    assert r.status_code == 422 and "end_date" in r.json()["error"]["fields"]
    for body in ({"name": " "}, {"name": "x" * 61}, {"start": "05/01/2027"}, {"start": 1767225600},
                 {"start": None}, {"end": "2101-01-01"}):
        assert add(client, **body).status_code == 422, body
    assert client.post("/api/admin/terms", json={}).status_code == 422


def test_who_may_do_what(client, db_session, world):
    assert client.get("/api/terms").status_code == 401 and add(client).status_code == 401
    for who in ("tutor", "student", "parent"):
        sign_in(client, f"{who}@mine.test")
        r = add(client)
        assert r.status_code == 403 and code(r) == "forbidden"
    make_user(db_session, email="boss@platform.test", role=Role.PLATFORM_ADMIN)
    sign_in(client, "boss@platform.test")
    assert client.get("/api/terms").status_code == 403
    pending = make_user(db_session, email="new@mine.test", role=Role.TUTOR)
    pending.academy_id, pending.status = world["mine"].id, UserStatus.PENDING
    db_session.commit()
    sign_in(client, "new@mine.test")
    r = client.get("/api/terms")
    assert r.status_code == 403 and code(r) == "account_pending"
    assert db_session.query(Term).count() == 0
