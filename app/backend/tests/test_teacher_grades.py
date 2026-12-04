"""S2-18: tutor grade entry and tutor history (contract 15.3, 15.4; FR-3.2 to 3.5; screens 38 to 40)."""
from datetime import date, timedelta

import pytest

from app.models import Academy, Class, Enrollment, GradeRecord, Role, Term, User
from test_auth_api import login, make_user

TODAY = date.today()


def person(db, academy, email, role, name):
    user = make_user(db, email=email, role=role)
    user.academy_id, user.full_name = academy.id, name
    db.commit()
    return user


def add(db, obj):
    db.add(obj)
    db.commit()
    return obj


@pytest.fixture()
def world(db_session):
    db = db_session
    w = {}
    academy = add(db, Academy(name="Mine"))
    other = add(db, Academy(name="Other"))
    w["admin"] = person(db, academy, "admin@mine.test", Role.ACADEMY_ADMIN, "Admin")
    w["tutor"] = person(db, academy, "tutor@mine.test", Role.TUTOR, "Tutor One")
    w["colleague"] = person(db, academy, "two@mine.test", Role.TUTOR, "Tutor Two")
    w["foreign_tutor"] = person(db, other, "tutor@other.test", Role.TUTOR, "Tutor Far")
    names = {"ayesha": "Ayesha", "bilal": "Bilal", "left": "Left Early", "late": "Late Joiner", "elsewhere": "Elsewhere"}
    for key, name in names.items():
        w[key] = person(db, academy, f"{key}@mine.test", Role.STUDENT, name)
    w["foreign_student"] = person(db, other, "student@other.test", Role.STUDENT, "Far Student")

    def cls(key, tutor, a=academy, active=True):
        w[key] = add(db, Class(academy_id=a.id, tutor_user_id=tutor.id, name=key.title(), subject="Mathematics",
                               code=key, start_date=TODAY - timedelta(days=300), is_active=active))

    cls("math", w["tutor"])
    cls("closed", w["tutor"], active=False)
    cls("physics", w["colleague"])
    cls("foreign", w["foreign_tutor"], other)

    def term(key, first, last, a=academy):
        w[key] = add(db, Term(academy_id=a.id, name=key, start_date=TODAY + timedelta(days=first),
                              end_date=TODAY + timedelta(days=last)))

    term("old", -200, -101)
    term("now", -100, 30)
    term("faraway", -100, 30, other)

    def enrol(key, student, c, first=-250, last=None):
        w[key] = add(db, Enrollment(class_id=w[c].id, student_user_id=w[student].id,
                                    start_date=TODAY + timedelta(days=first),
                                    end_date=None if last is None else TODAY + timedelta(days=last)))

    enrol("e_ayesha", "ayesha", "math")
    enrol("e_bilal", "bilal", "math")
    enrol("e_left", "left", "math", -250, -101)  # ended on the last day of the old term
    enrol("e_late", "late", "math", 31)  # starts the day after the current term
    enrol("e_closed", "ayesha", "closed")
    enrol("e_physics", "ayesha", "physics")
    enrol("e_elsewhere", "elsewhere", "physics")
    enrol("e_foreign", "foreign_student", "foreign")
    return w


def sign_in(client, user):
    client.cookies.clear()
    assert login(client, user.email).status_code == 200


def url(world, cls="math"):
    return f"/api/tutor/classes/{world[cls].id}/grades"


def put(client, world, records, term="now", title=None, cls="math"):
    body = {"term_id": world[term].id, "records": records}
    if title is not None:
        body["title"] = title
    return client.put(url(world, cls), json=body)


def rec(world, key, score, remark=None):
    return {"enrollment_id": world[key].id, "score": score, "remark": remark}


def count(db):
    return db.query(GradeRecord).count()


def test_own_classes_only_listed_with_inactive_ones_marked(client, world):
    sign_in(client, world["tutor"])
    r = client.get("/api/tutor/classes")
    assert r.status_code == 200
    assert [(c["name"], c["is_active"]) for c in r.json()["classes"]] == [("Closed", False), ("Math", True)]


def test_roster_is_everyone_whose_enrollment_overlaps_the_term(client, world):
    sign_in(client, world["tutor"])
    now = client.get(url(world), params={"term_id": world["now"].id}).json()
    assert [s["name"] for s in now["students"]] == ["Ayesha", "Bilal"]
    assert all(s["grade"] is None for s in now["students"])
    assert now["title"] == "Term grade" and now["titles"] == ["Term grade"]
    assert now["term"]["name"] == "now" and now["term"]["is_current"] is True and now["class_name"] == "Math"
    old = client.get(url(world), params={"term_id": world["old"].id}).json()
    assert [s["name"] for s in old["students"]] == ["Ayesha", "Bilal", "Left Early"]


def test_save_appends_rows_and_earlier_values_and_terms_stay(client, db_session, world):
    sign_in(client, world["tutor"])
    r = put(client, world, [rec(world, "e_ayesha", 60, "  Needs practice "), rec(world, "e_bilal", 100)])
    assert r.status_code == 200, r.text
    first = r.json()["students"][0]["grade"]
    assert first["score"] == 60 and first["remark"] == "Needs practice" and first["recorded_at"].endswith("Z")
    assert count(db_session) == 2
    r = put(client, world, [rec(world, "e_ayesha", 72.5, "Better"), rec(world, "e_bilal", 100)])
    assert [s["grade"]["score"] for s in r.json()["students"]] == [72.5, 100]
    assert count(db_session) == 3  # Bilal's row equal to the current grade added nothing
    put(client, world, [rec(world, "e_ayesha", 72.5, "Much better")])
    assert count(db_session) == 4  # a changed remark alone is a change
    put(client, world, [rec(world, "e_ayesha", 40)], term="old")
    now = client.get(url(world), params={"term_id": world["now"].id}).json()
    assert now["students"][0]["grade"]["score"] == 72.5 and now["students"][1]["grade"]["score"] == 100
    old = client.get(url(world), params={"term_id": world["old"].id}).json()
    assert old["students"][0]["grade"]["score"] == 40 and old["students"][1]["grade"] is None
    history = client.get(f"/api/tutor/students/{world['ayesha'].id}/grades").json()
    assert [g["score"] for g in history["grades"]] == [72.5, 72.5, 60, 40]
    assert {g["recorded_by"] for g in history["grades"]} == {"Tutor One"}


def test_titles_are_separate_and_other_capitals_mean_the_same_one(client, db_session, world):
    sign_in(client, world["tutor"])
    assert put(client, world, [rec(world, "e_ayesha", 10)], title="  Test 1 ").json()["title"] == "Test 1"
    r = put(client, world, [rec(world, "e_ayesha", 20)], title="TEST 1").json()
    assert r["title"] == "Test 1" and r["titles"] == ["Term grade", "Test 1"]
    assert r["students"][0]["grade"]["score"] == 20
    plain = client.get(url(world), params={"term_id": world["now"].id, "title": ""}).json()
    assert plain["title"] == "Term grade" and plain["students"][0]["grade"] is None
    again = client.get(url(world), params={"term_id": world["now"].id, "title": "test 1"}).json()
    assert again["students"][0]["grade"]["score"] == 20
    too_long = put(client, world, [rec(world, "e_ayesha", 1)], title="x" * 61)
    assert too_long.status_code == 422 and "title" in too_long.json()["error"]["fields"]


@pytest.mark.parametrize("score", [0, 100, 0.01, 99.99, 67.5])
def test_scores_at_the_edges_are_saved(client, world, score):
    sign_in(client, world["tutor"])
    r = put(client, world, [rec(world, "e_ayesha", score)])
    assert r.status_code == 200 and r.json()["students"][0]["grade"]["score"] == score


@pytest.mark.parametrize("score, message", [(-0.01, "Score must be between 0 and 100."),
                                            (100.01, "Score must be between 0 and 100."),
                                            (10 ** 40, "Score must be between 0 and 100."),
                                            (1e300, "Score must be between 0 and 100."),
                                            (50.555, "Use at most 2 decimals.")])
def test_a_bad_score_names_the_row_and_saves_nothing(client, db_session, world, score, message):
    sign_in(client, world["tutor"])
    r = put(client, world, [rec(world, "e_ayesha", 80), rec(world, "e_bilal", score)])
    assert r.status_code == 422
    error = r.json()["error"]
    assert error["code"] == "invalid_score"
    assert error["rows"] == [{"enrollment_id": world["e_bilal"].id, "name": "Bilal", "message": message}]
    assert count(db_session) == 0


@pytest.mark.parametrize("score", ["80", True, None, "NaN"])
def test_a_score_that_is_not_a_number_is_refused(client, db_session, world, score):
    sign_in(client, world["tutor"])
    r = put(client, world, [rec(world, "e_ayesha", score)])
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"
    assert count(db_session) == 0


@pytest.mark.parametrize("raw", ["NaN", "Infinity", "-Infinity"])
def test_nan_and_infinity_in_raw_json_are_refused(client, db_session, world, raw):
    sign_in(client, world["tutor"])
    body = f'{{"term_id": {world["now"].id}, "records": [{{"enrollment_id": {world["e_ayesha"].id}, "score": {raw}}}]}}'
    r = client.put(url(world), content=body, headers={"Content-Type": "application/json"})
    assert r.status_code == 422 and count(db_session) == 0


@pytest.mark.parametrize("key", ["e_left", "e_late", "e_physics", "e_foreign"])
def test_an_enrollment_outside_this_class_and_term_saves_nothing(client, db_session, world, key):
    sign_in(client, world["tutor"])
    r = put(client, world, [rec(world, "e_ayesha", 80), rec(world, key, 80)])
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_student"
    assert count(db_session) == 0


def test_other_bad_requests(client, db_session, world):
    sign_in(client, world["tutor"])
    twice = put(client, world, [rec(world, "e_ayesha", 1), rec(world, "e_ayesha", 2)])
    assert twice.status_code == 422 and twice.json()["error"]["code"] == "validation_error"
    assert put(client, world, []).status_code == 422
    assert put(client, world, [rec(world, "e_ayesha", 1, "x" * 501)]).status_code == 422
    assert put(client, world, [rec(world, "e_ayesha", 1, "x" * 500)], title="Long").status_code == 200
    assert client.get(url(world)).status_code == 422  # term_id is required
    assert put(client, world, [rec(world, "e_ayesha", 1)], term="faraway").status_code == 404
    assert client.get(url(world), params={"term_id": world["faraway"].id}).status_code == 404
    assert client.get(url(world), params={"term_id": 999999}).status_code == 404
    assert count(db_session) == 1


def test_inactive_class_can_be_read_but_not_graded(client, db_session, world):
    sign_in(client, world["tutor"])
    assert client.get(url(world, "closed"), params={"term_id": world["now"].id}).status_code == 200
    r = put(client, world, [rec(world, "e_closed", 50)], cls="closed")
    assert r.status_code == 409 and r.json()["error"]["code"] == "class_inactive"
    assert count(db_session) == 0


def test_a_tutor_cannot_see_or_grade_a_class_they_do_not_teach(client, db_session, world):
    sign_in(client, world["tutor"])
    for cls, status in (("physics", 403), ("foreign", 404)):
        assert client.get(url(world, cls), params={"term_id": world["now"].id}).status_code == status
        assert put(client, world, [rec(world, "e_physics", 50)], cls=cls).status_code == status
    assert client.get("/api/tutor/classes/999999/grades", params={"term_id": world["now"].id}).status_code == 404
    assert count(db_session) == 0


def test_tutor_history_holds_only_the_tutors_own_classes(client, world):
    sign_in(client, world["colleague"])
    assert put(client, world, [rec(world, "e_physics", 33)], cls="physics").status_code == 200
    sign_in(client, world["tutor"])
    assert put(client, world, [rec(world, "e_ayesha", 90)]).status_code == 200
    mine = client.get(f"/api/tutor/students/{world['ayesha'].id}/grades").json()
    assert [(g["class_name"], g["score"]) for g in mine["grades"]] == [("Math", 90)]
    assert client.get(f"/api/tutor/students/{world['elsewhere'].id}/grades").status_code == 403
    for key in ("foreign_student", "colleague"):
        assert client.get(f"/api/tutor/students/{world[key].id}/grades").status_code == 404


def test_the_admin_history_shows_what_the_tutor_saved(client, world):
    sign_in(client, world["tutor"])
    put(client, world, [rec(world, "e_ayesha", 55, "First")], title="Test 1")
    put(client, world, [rec(world, "e_ayesha", 65, "Retake")], title="Test 1")
    sign_in(client, world["admin"])
    rows = client.get("/api/admin/grades", params={"student_user_id": world["ayesha"].id}).json()["grades"]
    assert [(g["title"], g["score"], g["remark"], g["recorded_by"]) for g in rows] == [
        ("Test 1", 65, "Retake", "Tutor One"), ("Test 1", 55, "First", "Tutor One")]


@pytest.mark.parametrize("who, status", [("admin", 403), ("ayesha", 403), (None, 401)])
def test_only_tutors(client, world, who, status):
    if who:
        sign_in(client, world[who])
    assert client.get("/api/tutor/classes").status_code == status
    assert client.get(url(world), params={"term_id": world["now"].id}).status_code == status
    assert put(client, world, [rec(world, "e_ayesha", 1)]).status_code == status
    assert client.get(f"/api/tutor/students/{world['ayesha'].id}/grades").status_code == status
