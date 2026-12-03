"""S2-18: admin grade history (contract 15.4, FR-3.4, FR-3.5). Rows are inserted by the test (the grade entry API is
the Product Owner's)."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.grades.history import grade_history
from app.models import Academy, Class, Enrollment, GradeRecord, Role, Term, User
from test_auth_api import login, make_user

TODAY = date.today()
URL = "/api/admin/grades"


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
        academy = Academy(name=f"{key} academy")
        db.add(academy)
        db.commit()
        admin = person(db, academy, f"admin@{key}.test", Role.ACADEMY_ADMIN, f"Admin {key}")
        tutor = person(db, academy, f"tutor@{key}.test", Role.TUTOR, f"Tutor {key}")
        student = person(db, academy, f"student@{key}.test", Role.STUDENT, f"Student {key}")
        cls = Class(academy_id=academy.id, tutor_user_id=tutor.id, name=f"Math {key}", subject="Mathematics",
                    code=f"M-{key}", start_date=TODAY - timedelta(days=200))
        db.add(cls)
        db.commit()
        enrollment = Enrollment(class_id=cls.id, student_user_id=student.id, start_date=TODAY - timedelta(days=100))
        old = Term(academy_id=academy.id, name="Old Term", start_date=TODAY - timedelta(days=180),
                   end_date=TODAY - timedelta(days=91))
        new = Term(academy_id=academy.id, name="New Term", start_date=TODAY - timedelta(days=90),
                   end_date=TODAY + timedelta(days=30))
        db.add_all([enrollment, old, new])
        db.commit()
        out[key] = dict(academy=academy, admin=admin, tutor=tutor, student=student, cls=cls, enrollment=enrollment,
                        old=old, new=new)
    return out


def grade(db, w, term, score, title="Term grade", remark=None, by=None):
    row = GradeRecord(enrollment_id=w["enrollment"].id, term_id=w[term].id, title=title, score=Decimal(str(score)),
                      remark=remark, recorded_by_user_id=(by or w["tutor"]).id)
    db.add(row)
    db.commit()
    return row


def sign_in(client, user):
    client.cookies.clear()
    assert login(client, user.email).status_code == 200


def test_every_row_is_listed_newest_term_first_then_newest_row_first(client, db_session, world):
    w = world["mine"]
    a = grade(db_session, w, "old", 50)
    b = grade(db_session, w, "new", 60, remark="Needs practice")
    c = grade(db_session, w, "new", 72.5, remark="Better")  # an update: a second row, the first stays
    d = grade(db_session, w, "new", 90, title="Test 1")
    sign_in(client, w["admin"])
    r = client.get(URL, params={"student_user_id": w["student"].id})
    assert r.status_code == 200
    body = r.json()
    assert body["student"] == {"id": w["student"].id, "full_name": "Student mine"}
    assert [g["id"] for g in body["grades"]] == [d.id, c.id, b.id, a.id]
    first = body["grades"][0]
    assert set(first) == {"id", "term", "class_id", "class_name", "subject", "title", "score", "remark",
                          "recorded_at", "recorded_by"}
    assert first["term"] == {"id": w["new"].id, "name": "New Term"}
    assert (first["class_id"], first["class_name"], first["subject"]) == (w["cls"].id, "Math mine", "Mathematics")
    assert first["title"] == "Test 1" and first["score"] == 90 and first["remark"] is None
    assert first["recorded_by"] == "Tutor mine" and first["recorded_at"].startswith(str(TODAY.year))
    assert body["grades"][1]["score"] == 72.5 and body["grades"][2]["score"] == 60  # older value still there
    assert body["grades"][2]["remark"] == "Needs practice"


def test_no_grades_is_an_empty_list(client, world):
    w = world["mine"]
    sign_in(client, w["admin"])
    r = client.get(URL, params={"student_user_id": w["student"].id})
    assert r.status_code == 200 and r.json()["grades"] == []


def test_another_academys_student_and_unknown_ids_are_404(client, db_session, world):
    grade(db_session, world["other"], "new", 80)
    sign_in(client, world["mine"]["admin"])
    assert client.get(URL, params={"student_user_id": world["other"]["student"].id}).status_code == 404
    assert client.get(URL, params={"student_user_id": 99999}).status_code == 404


def test_only_students_count(client, world):
    w = world["mine"]
    sign_in(client, w["admin"])
    assert client.get(URL, params={"student_user_id": w["tutor"].id}).status_code == 404
    assert client.get(URL, params={"student_user_id": w["admin"].id}).status_code == 404


def test_a_deactivated_student_history_stays_readable(client, db_session, world):
    w = world["mine"]
    grade(db_session, w, "new", 70)
    w["student"].is_active = False
    db_session.commit()
    sign_in(client, w["admin"])
    r = client.get(URL, params={"student_user_id": w["student"].id})
    assert r.status_code == 200 and len(r.json()["grades"]) == 1


@pytest.mark.parametrize("params", [{}, {"student_user_id": "x"}, {"student_user_id": 0}, {"student_user_id": -1},
                                    {"student_user_id": 2**31}])
def test_a_missing_or_bad_student_id_is_422(client, world, params):
    sign_in(client, world["mine"]["admin"])
    r = client.get(URL, params=params)
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_roles(client, world):
    w = world["mine"]
    assert client.get(URL, params={"student_user_id": w["student"].id}).status_code == 401
    for who in ("tutor", "student"):
        sign_in(client, w[who])
        assert client.get(URL, params={"student_user_id": w["student"].id}).status_code == 403


def test_the_reader_can_limit_rows_to_some_classes(db_session, world):
    w = world["mine"]
    grade(db_session, w, "new", 70)
    other_class = Class(academy_id=w["academy"].id, tutor_user_id=w["tutor"].id, name="Physics", subject="Physics",
                        code="P1", start_date=TODAY - timedelta(days=200))
    db_session.add(other_class)
    db_session.commit()
    second = Enrollment(class_id=other_class.id, student_user_id=w["student"].id, start_date=TODAY - timedelta(days=50))
    db_session.add(second)
    db_session.commit()
    db_session.add(GradeRecord(enrollment_id=second.id, term_id=w["new"].id, title="Term grade", score=Decimal("55"),
                               recorded_by_user_id=w["tutor"].id))
    db_session.commit()
    student = db_session.get(User, w["student"].id)
    assert len(grade_history(db_session, student)["grades"]) == 2
    only = grade_history(db_session, student, {w["cls"].id})["grades"]
    assert [g["class_name"] for g in only] == ["Math mine"]
    assert grade_history(db_session, student, set())["grades"] == []


def test_grades_stay_with_an_ended_or_transferred_enrollment(client, db_session, world):
    w = world["mine"]
    grade(db_session, w, "old", 66)
    w["enrollment"].end_date = TODAY - timedelta(days=95)
    db_session.commit()
    sign_in(client, w["admin"])
    r = client.get(URL, params={"student_user_id": w["student"].id})
    assert [g["score"] for g in r.json()["grades"]] == [66]
