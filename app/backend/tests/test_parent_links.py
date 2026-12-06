"""S2-08 links and S2-17 parent API (contract 20): the admin links an existing parent, lists and removes links; a
parent sees each linked child (attendance, upcoming, grades, amount owed) and no other child."""
from datetime import date, time, timedelta
from decimal import Decimal

import pytest

from app.models import (Academy, Attendance, Class, ClassSession, Enrollment, FeeStructure, GradeRecord, Invoice,
                        ParentChild, Role, Term)
from test_auth_api import login, make_user

TODAY = date.today()


def person(db, academy, email, role, name, **changes):
    user = make_user(db, email=email, role=role)
    user.academy_id, user.full_name = academy.id, name
    for key, value in changes.items():
        setattr(user, key, value)
    db.commit()
    return user


def add(db, row):
    db.add(row)
    db.commit()
    return row


@pytest.fixture()
def world(db_session):
    db = db_session
    academy = add(db, Academy(name="Mine", currency="PKR"))
    other = add(db, Academy(name="Other", currency="USD"))
    w = {"db": db, "academy": academy, "other": other}
    w["admin"] = person(db, academy, "admin@mine.test", Role.ACADEMY_ADMIN, "Admin")
    w["tutor"] = person(db, academy, "tutor@mine.test", Role.TUTOR, "Tutor")
    w["mum"] = person(db, academy, "mum@mine.test", Role.PARENT, "Fatima Malik")
    w["dad"] = person(db, academy, "dad@mine.test", Role.PARENT, "Omar Malik")
    w["zain"] = person(db, academy, "zain@mine.test", Role.STUDENT, "Zain Malik")
    w["aisha"] = person(db, academy, "aisha@mine.test", Role.STUDENT, "Aisha Malik")
    w["stranger"] = person(db, academy, "stranger@mine.test", Role.STUDENT, "Stranger Kid")
    w["far_parent"] = person(db, other, "p@other.test", Role.PARENT, "Far Parent")
    w["far_kid"] = person(db, other, "k@other.test", Role.STUDENT, "Far Kid")
    w["math"] = add(db, Class(academy_id=academy.id, tutor_user_id=w["tutor"].id, name="Math 101", subject="Math",
                              code="M", start_date=TODAY - timedelta(days=100)))
    return w


def as_(client, email):
    assert login(client, email).status_code == 200
    return client


def invoice(db, world, student, enrollment, total):
    fee = add(db, FeeStructure(academy_id=world["academy"].id, class_id=world["math"].id, name="Tuition",
                               amount=Decimal(total), billing_cycle="monthly"))
    return add(db, Invoice(academy_id=world["academy"].id, enrollment_id=enrollment.id, student_user_id=student.id,
                           fee_structure_id=fee.id, period_start=TODAY.replace(day=1), period_end=TODAY.replace(day=1),
                           due_date=TODAY + timedelta(days=5), currency="PKR", tax_rate=Decimal("0"),
                           subtotal=Decimal(total), tax_amount=Decimal("0"), total=Decimal(total)))


def link(db, parent, child):
    return add(db, ParentChild(parent_user_id=parent.id, child_user_id=child.id))


# ---- admin: link, list, remove
def test_admin_links_an_existing_parent_lists_and_removes(client, world):
    as_(client, "admin@mine.test")
    assert client.get("/api/admin/parents").json()["parents"][0]["children"] == []
    r = client.post("/api/admin/parent-links", json={"parent_user_id": world["mum"].id, "child_user_id": world["zain"].id})
    assert r.status_code == 201
    body = r.json()
    assert body["parent"] == {"id": world["mum"].id, "full_name": "Fatima Malik", "email": "mum@mine.test"}
    assert body["child"]["full_name"] == "Zain Malik" and body["created_at"].endswith("Z")
    client.post("/api/admin/parent-links", json={"parent_user_id": world["mum"].id, "child_user_id": world["aisha"].id})
    client.post("/api/admin/parent-links", json={"parent_user_id": world["dad"].id, "child_user_id": world["zain"].id})
    links = client.get("/api/admin/parent-links").json()["links"]
    assert [(x["parent"]["full_name"], x["child"]["full_name"]) for x in links] == [
        ("Fatima Malik", "Aisha Malik"), ("Fatima Malik", "Zain Malik"), ("Omar Malik", "Zain Malik")]
    parents = {p["full_name"]: p for p in client.get("/api/admin/parents").json()["parents"]}
    assert [c["full_name"] for c in parents["Fatima Malik"]["children"]] == ["Aisha Malik", "Zain Malik"]
    assert client.delete(f"/api/admin/parent-links/{links[0]['id']}").status_code == 204
    assert len(client.get("/api/admin/parent-links").json()["links"]) == 2
    assert client.delete(f"/api/admin/parent-links/{links[0]['id']}").status_code == 404


def test_linking_twice_is_409_and_other_ids_are_404(client, world):
    as_(client, "admin@mine.test")
    ok = {"parent_user_id": world["mum"].id, "child_user_id": world["zain"].id}
    assert client.post("/api/admin/parent-links", json=ok).status_code == 201
    again = client.post("/api/admin/parent-links", json=ok)
    assert again.status_code == 409 and again.json()["error"]["code"] == "already_linked"
    bad = [({"parent_user_id": world["far_parent"].id, "child_user_id": world["zain"].id}, "parent"),
           ({"parent_user_id": world["mum"].id, "child_user_id": world["far_kid"].id}, "student"),
           ({"parent_user_id": world["zain"].id, "child_user_id": world["aisha"].id}, "parent"),
           ({"parent_user_id": world["mum"].id, "child_user_id": world["dad"].id}, "student"),
           ({"parent_user_id": 99999, "child_user_id": world["aisha"].id}, "parent"),
           ({"parent_user_id": world["mum"].id, "child_user_id": 99999}, "student")]
    for body, who in bad:
        r = client.post("/api/admin/parent-links", json=body)
        assert r.status_code == 404 and who in r.json()["error"]["message"], body
    world["aisha"].is_active = False
    world["db"].commit()
    assert client.post("/api/admin/parent-links", json={"parent_user_id": world["mum"].id,
                                                        "child_user_id": world["aisha"].id}).status_code == 404


@pytest.mark.parametrize("body", [{}, {"parent_user_id": 1}, {"parent_user_id": "x", "child_user_id": 2},
                                  {"parent_user_id": 0, "child_user_id": 2}, {"parent_user_id": 1.5, "child_user_id": 2}])
def test_bad_link_bodies_are_422(client, world, body):
    as_(client, "admin@mine.test")
    assert client.post("/api/admin/parent-links", json=body).status_code == 422


def test_an_admin_cannot_remove_the_link_of_another_academy(client, world):
    row = link(world["db"], world["far_parent"], world["far_kid"])
    as_(client, "admin@mine.test")
    assert client.delete(f"/api/admin/parent-links/{row.id}").status_code == 404
    assert world["db"].get(ParentChild, row.id) is not None
    assert client.get("/api/admin/parent-links").json()["links"] == []


@pytest.mark.parametrize("email", ["tutor@mine.test", "mum@mine.test", "zain@mine.test"])
def test_only_the_admin_manages_links(client, world, email):
    as_(client, email)
    for call in (client.get("/api/admin/parents"), client.get("/api/admin/parent-links"),
                 client.post("/api/admin/parent-links", json={"parent_user_id": 1, "child_user_id": 2}),
                 client.delete("/api/admin/parent-links/1")):
        assert call.status_code == 403


def test_links_need_a_session(client, world):
    assert client.get("/api/admin/parent-links").status_code == 401
    assert client.get("/api/parent/children").status_code == 401


# ---- parent: children and dashboard
def test_a_parent_with_two_children_switches_between_them_and_sees_no_other_child(client, world):
    db = world["db"]
    link(db, world["mum"], world["zain"])
    link(db, world["mum"], world["aisha"])
    link(db, world["dad"], world["zain"])
    add(db, Enrollment(class_id=world["math"].id, student_user_id=world["zain"].id,
                       start_date=TODAY - timedelta(days=30)))
    as_(client, "mum@mine.test")
    kids = client.get("/api/parent/children").json()["children"]
    assert [(k["full_name"], k["class_names"]) for k in kids] == [("Aisha Malik", []), ("Zain Malik", ["Math 101"])]
    for kid in kids:
        d = client.get(f"/api/parent/children/{kid['id']}/dashboard")
        assert d.status_code == 200
        assert d.json()["student"] == {"id": kid["id"], "full_name": kid["full_name"]}
    for stranger in (world["stranger"], world["far_kid"], world["mum"], world["admin"]):
        r = client.get(f"/api/parent/children/{stranger.id}/dashboard")
        assert r.status_code == 404 and r.json()["error"]["message"] == "We could not find that child."
    as_(client, "dad@mine.test")
    assert [k["full_name"] for k in client.get("/api/parent/children").json()["children"]] == ["Zain Malik"]
    assert client.get(f"/api/parent/children/{world['aisha'].id}/dashboard").status_code == 404


def test_the_dashboard_shows_attendance_upcoming_grades_and_amount_owed_of_that_child_only(client, world):
    db, zain, aisha = world["db"], world["zain"], world["aisha"]
    link(db, world["mum"], zain)
    link(db, world["mum"], aisha)
    enrol = {s.id: add(db, Enrollment(class_id=world["math"].id, student_user_id=s.id,
                                      start_date=TODAY - timedelta(days=60))) for s in (zain, aisha)}

    def session(days, hour=9):
        return add(db, ClassSession(class_id=world["math"].id, session_date=TODAY + timedelta(days=days),
                                    start_time=time(hour), end_time=time(hour + 1), status="scheduled"))

    past = [session(-1 - i, 8 + i) for i in range(3)]
    for child, statuses in ((zain, ["present", "absent", "present"]), (aisha, ["absent", "absent"])):
        for sess, status in zip(past, statuses):
            add(db, Attendance(session_id=sess.id, student_user_id=child.id,
                               enrollment_id=enrol[child.id].id, status=status, marked_by_user_id=world["tutor"].id))
    session(2)
    term = add(db, Term(academy_id=world["academy"].id, name="Term 1", start_date=TODAY - timedelta(days=90),
                        end_date=TODAY + timedelta(days=90)))
    for child, score in ((zain, 70), (zain, 85), (aisha, 40)):  # zain's Term grade corrected from 70 to 85
        add(db, GradeRecord(enrollment_id=enrol[child.id].id, term_id=term.id, score=Decimal(score),
                            recorded_by_user_id=world["tutor"].id))
    add(db, GradeRecord(enrollment_id=enrol[zain.id].id, term_id=term.id, title="Test 1", score=Decimal("60"),
                        remark="ok", recorded_by_user_id=world["tutor"].id))
    invoice(db, world, zain, enrol[zain.id], "1165.00")
    invoice(db, world, aisha, enrol[aisha.id], "500.00")
    as_(client, "mum@mine.test")
    z = client.get(f"/api/parent/children/{zain.id}/dashboard").json()
    a = client.get(f"/api/parent/children/{aisha.id}/dashboard").json()
    assert z["attendance"] == {"present": 2, "absent": 1, "percent": 67}
    assert a["attendance"] == {"present": 0, "absent": 2, "percent": 0}
    assert len(z["upcoming"]) == 1 and z["upcoming"][0]["class_name"] == "Math 101"
    assert z["amount_due"] == {"amount": "1165.00", "currency": "PKR", "unpaid_invoices": 1}
    assert a["amount_due"]["amount"] == "500.00"
    assert [(g["title"], g["score"]) for g in z["grades"]] == [("Test 1", 60.0), ("Term grade", 85.0)]
    assert z["grades"][0]["remark"] == "ok" and z["grades"][0]["term_name"] == "Term 1"
    assert [g["score"] for g in a["grades"]] == [40.0]
    assert z["latest_grade"]["class_name"] == "Math 101" and len(z["history"]) == 3


def test_a_deactivated_or_unlinked_child_disappears_and_a_removed_link_closes_the_door(client, world):
    db = world["db"]
    row = link(db, world["mum"], world["zain"])
    as_(client, "mum@mine.test")
    url = f"/api/parent/children/{world['zain'].id}/dashboard"
    assert client.get(url).status_code == 200
    world["zain"].is_active = False
    db.commit()
    assert client.get("/api/parent/children").json()["children"] == []
    assert client.get(url).status_code == 404
    world["zain"].is_active = True
    db.commit()
    assert client.get(url).status_code == 200
    db.delete(row)
    db.commit()
    assert client.get(url).status_code == 404 and client.get("/api/parent/children").json() == {"children": []}


def test_a_link_across_academies_shows_nothing(client, world):
    row = link(world["db"], world["mum"], world["far_kid"])  # cannot be made through the API, but a bad row must not leak
    as_(client, "mum@mine.test")
    assert client.get("/api/parent/children").json()["children"] == []
    assert client.get(f"/api/parent/children/{world['far_kid'].id}/dashboard").status_code == 404
    as_(client, "admin@mine.test")
    assert client.get("/api/admin/parent-links").json()["links"] == []
    assert row.id


@pytest.mark.parametrize("email", ["zain@mine.test", "tutor@mine.test", "admin@mine.test"])
def test_only_parents_use_the_parent_routes(client, world, email):
    as_(client, email)
    assert client.get("/api/parent/children").status_code == 403
    assert client.get("/api/parent/children/1/dashboard").status_code == 403


def test_child_id_must_be_an_integer(client, world):
    as_(client, "mum@mine.test")
    assert client.get("/api/parent/children/abc/dashboard").status_code == 422
    assert client.get("/api/parent/children/0/dashboard").status_code == 422


def test_the_parent_can_pay_only_for_a_linked_child_after_a_link_is_made(client, world):
    """The link made by the admin is the same table the payment routes use (contract 16)."""
    db = world["db"]
    en = add(db, Enrollment(class_id=world["math"].id, student_user_id=world["zain"].id,
                            start_date=TODAY - timedelta(days=30)))
    invoice(db, world, world["zain"], en, "100")
    as_(client, "mum@mine.test")
    assert client.get(f"/api/me/invoices?child_user_id={world['zain'].id}").status_code == 404 or \
        client.get(f"/api/me/invoices?child_user_id={world['zain'].id}").json()["invoices"] == []
    as_(client, "admin@mine.test")
    client.post("/api/admin/parent-links", json={"parent_user_id": world["mum"].id, "child_user_id": world["zain"].id})
    as_(client, "mum@mine.test")
    assert len(client.get(f"/api/me/invoices?child_user_id={world['zain'].id}").json()["invoices"]) == 1
