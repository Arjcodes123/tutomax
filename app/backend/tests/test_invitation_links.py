"""S2-08, my part (Day 5): class_id on a student invitation and child_user_id on a parent invitation (contract 12.2).
The link is checked when the invitation is made and applied when it is accepted."""
from datetime import date, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.email.base import EmailBackend
from app.email.service import EmailService, set_email_service
from app.models import Academy, Class, Enrollment, Invitation, ParentChild, Role, User
from test_auth_api import login, make_user

URL = "/api/invitations"
PASSWORD = {"password": "Str0ng-pass-1", "confirm_password": "Str0ng-pass-1"}


class Mail(EmailBackend):
    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)
        return message.id


@pytest.fixture()
def mail():
    backend = Mail()
    set_email_service(EmailService(backend))
    yield backend
    set_email_service(None)


@pytest.fixture()
def w(client, db_session, mail):
    mine, other = Academy(name="Mine Academy"), Academy(name="Other Academy")
    db_session.add_all([mine, other])
    db_session.commit()
    out = {"mine": mine, "other": other}
    for key, academy in (("mine", mine), ("other", other)):
        boss = make_user(db_session, email=f"admin@{key}.test", role=Role.ACADEMY_ADMIN)
        boss.academy_id = academy.id
        tutor = make_user(db_session, email=f"tutor@{key}.test", role=Role.TUTOR)
        tutor.academy_id = academy.id
        student = make_user(db_session, email=f"kid@{key}.test", role=Role.STUDENT)
        student.academy_id = academy.id
        db_session.commit()
        cls = Class(academy_id=academy.id, tutor_user_id=tutor.id, name=f"Math {key}", subject="Maths",
                    code=f"M-{key}", start_date=date.today() - timedelta(days=30))
        db_session.add(cls)
        db_session.commit()
        out.update({f"{key}_admin": boss, f"{key}_class": cls, f"{key}_kid": student, f"{key}_tutor": tutor})
    assert login(client, "admin@mine.test").status_code == 200
    return out


def invite(client, email, role, **extra):
    return client.post(URL, json={"email": email, "full_name": "Zain Malik", "role": role, **extra})


def token_of(mail, to):
    msg = [m for m in mail.sent if m.to == to][-1]
    return msg.meta["link"].split("token=")[1]


def accept(client, mail, to):
    return client.post(f"{URL}/{token_of(mail, to)}/accept", json=PASSWORD)


# --- student and class ---

def test_student_invited_into_a_class_is_enrolled_from_today_at_accept(client, db_session, w, mail):
    r = invite(client, "new.kid@example.test", "student", class_id=w["mine_class"].id)
    assert r.status_code == 201
    assert db_session.scalar(select(Enrollment)) is None  # nothing before the link is accepted
    a = accept(client, mail, "new.kid@example.test")
    assert a.status_code == 201 and a.json()["link_applied"] is True
    user = db_session.scalar(select(User).where(User.email == "new.kid@example.test"))
    row = db_session.scalar(select(Enrollment).where(Enrollment.student_user_id == user.id))
    assert row.class_id == w["mine_class"].id and row.start_date == date.today() and row.end_date is None


def test_class_that_starts_later_enrolls_from_its_start_date(client, db_session, w, mail):
    w["mine_class"].start_date = date.today() + timedelta(days=10)
    db_session.commit()
    invite(client, "later@example.test", "student", class_id=w["mine_class"].id)
    assert accept(client, mail, "later@example.test").json()["link_applied"] is True
    assert db_session.scalar(select(Enrollment)).start_date == date.today() + timedelta(days=10)


def test_invitation_without_link_has_no_link_applied_key(client, w, mail):
    invite(client, "plain@example.test", "student")
    assert "link_applied" not in accept(client, mail, "plain@example.test").json()


def test_class_deactivated_before_accept_keeps_the_account_and_says_false(client, db_session, w, mail):
    invite(client, "late@example.test", "student", class_id=w["mine_class"].id)
    w["mine_class"].is_active = False
    db_session.commit()
    a = accept(client, mail, "late@example.test")
    assert a.status_code == 201 and a.json()["link_applied"] is False
    assert db_session.scalar(select(User).where(User.email == "late@example.test")) is not None
    assert db_session.scalar(select(Enrollment)) is None


def test_class_that_ended_before_accept_is_not_applied(client, db_session, w, mail):
    invite(client, "ended@example.test", "student", class_id=w["mine_class"].id)
    w["mine_class"].end_date = date.today() - timedelta(days=1)
    db_session.commit()
    assert accept(client, mail, "ended@example.test").json()["link_applied"] is False


def test_class_errors_at_invite_time(client, db_session, w):
    assert invite(client, "a@example.test", "student", class_id=99999).status_code == 404
    other = invite(client, "b@example.test", "student", class_id=w["other_class"].id)
    assert other.status_code == 404 and other.json()["error"]["code"] == "not_found"  # other academy: same as unknown
    w["mine_class"].is_active = False
    db_session.commit()
    off = invite(client, "c@example.test", "student", class_id=w["mine_class"].id)
    assert off.status_code == 409 and off.json()["error"]["code"] == "class_inactive"
    w["mine_class"].is_active = True
    w["mine_class"].end_date = date.today() - timedelta(days=1)
    db_session.commit()
    gone = invite(client, "d@example.test", "student", class_id=w["mine_class"].id)
    assert gone.status_code == 422 and "class_id" in gone.json()["error"]["fields"]
    assert db_session.scalar(select(Invitation).where(Invitation.class_id.is_not(None))) is None


@pytest.mark.parametrize("role", ["tutor", "parent"])
def test_class_only_for_a_student(client, w, role):
    r = invite(client, "x@example.test", role, class_id=w["mine_class"].id)
    assert r.status_code == 422
    assert r.json()["error"]["fields"]["class_id"] == "Only a student can be added to a class."


@pytest.mark.parametrize("bad", ["3", 1.5, True, 0, -1, 2 ** 31])
def test_bad_ids_are_422(client, w, bad):
    for field in ("class_id", "child_user_id"):
        r = invite(client, "x@example.test", "student" if field == "class_id" else "parent", **{field: bad})
        assert r.status_code == 422, (field, bad)


# --- parent and child ---

def test_parent_invited_with_a_child_is_linked_at_accept(client, db_session, w, mail):
    r = invite(client, "mum@example.test", "parent", child_user_id=w["mine_kid"].id)
    assert r.status_code == 201
    assert db_session.scalar(select(ParentChild)) is None
    a = accept(client, mail, "mum@example.test")
    assert a.status_code == 201 and a.json()["link_applied"] is True
    mum = db_session.scalar(select(User).where(User.email == "mum@example.test"))
    link = db_session.scalar(select(ParentChild))
    assert (link.parent_user_id, link.child_user_id) == (mum.id, w["mine_kid"].id)


def test_child_errors_at_invite_time(client, db_session, w):
    assert invite(client, "a@example.test", "parent", child_user_id=99999).status_code == 404
    assert invite(client, "b@example.test", "parent", child_user_id=w["other_kid"].id).status_code == 404
    assert invite(client, "c@example.test", "parent", child_user_id=w["mine_tutor"].id).status_code == 404
    w["mine_kid"].is_active = False
    db_session.commit()
    assert invite(client, "d@example.test", "parent", child_user_id=w["mine_kid"].id).status_code == 404
    assert db_session.scalar(select(Invitation).where(Invitation.role == Role.PARENT)) is None


@pytest.mark.parametrize("role", ["tutor", "student"])
def test_child_only_for_a_parent(client, w, role):
    r = invite(client, "x@example.test", role, child_user_id=w["mine_kid"].id)
    assert r.status_code == 422 and "child_user_id" in r.json()["error"]["fields"]


def test_child_deactivated_before_accept_keeps_the_account_and_says_false(client, db_session, w, mail):
    invite(client, "mum@example.test", "parent", child_user_id=w["mine_kid"].id)
    w["mine_kid"].is_active = False
    db_session.commit()
    a = accept(client, mail, "mum@example.test")
    assert a.status_code == 201 and a.json()["link_applied"] is False
    assert db_session.scalar(select(ParentChild)) is None


def test_two_parents_for_one_child_are_possible(db_session, w):
    mum = make_user(db_session, email="m@example.test", role=Role.PARENT)
    dad = make_user(db_session, email="d@example.test", role=Role.PARENT)
    db_session.add_all([ParentChild(parent_user_id=mum.id, child_user_id=w["mine_kid"].id),
                        ParentChild(parent_user_id=dad.id, child_user_id=w["mine_kid"].id)])
    db_session.commit()
    assert len(db_session.scalars(select(ParentChild)).all()) == 2


def test_the_same_pair_twice_is_refused_by_the_table(db_session, w):
    mum = make_user(db_session, email="m@example.test", role=Role.PARENT)
    db_session.add(ParentChild(parent_user_id=mum.id, child_user_id=w["mine_kid"].id))
    db_session.commit()
    db_session.add(ParentChild(parent_user_id=mum.id, child_user_id=w["mine_kid"].id))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


# --- list and resend carry the link ---

def test_list_shows_the_link_and_resend_keeps_it(client, db_session, w, mail):
    first = invite(client, "kid2@example.test", "student", class_id=w["mine_class"].id).json()
    invite(client, "dad@example.test", "parent", child_user_id=w["mine_kid"].id)
    rows = {row["email"]: row for row in client.get(URL).json()["invitations"]}
    assert rows["kid2@example.test"]["class_id"] == w["mine_class"].id
    assert rows["kid2@example.test"]["class_name"] == "Math mine"
    assert rows["dad@example.test"]["child_user_id"] == w["mine_kid"].id
    assert rows["dad@example.test"]["child_name"] == "Sana Khan"
    assert rows["dad@example.test"]["class_id"] is None
    again = client.post(f"{URL}/{first['id']}/resend")
    assert again.status_code == 201
    assert accept(client, mail, "kid2@example.test").json()["link_applied"] is True
    assert db_session.scalar(select(Enrollment)) is not None


def test_a_plain_reinvite_of_the_same_address_has_no_link(client, db_session, w, mail):
    invite(client, "kid3@example.test", "student", class_id=w["mine_class"].id)
    invite(client, "kid3@example.test", "student")  # replaces the first link: the newest wins
    assert "link_applied" not in accept(client, mail, "kid3@example.test").json()
    assert db_session.scalar(select(Enrollment)) is None


def test_no_session_is_401(client, w):
    client.post("/api/auth/logout")
    assert invite(client, "x@example.test", "student", class_id=1).status_code == 401
