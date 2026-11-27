"""End-to-end backend flow (Day 6, Javeria): everything goes through the real HTTP routes and the real cookie.

invite -> accept -> OTP (read from the outbox) -> login -> tutor dashboard -> attendance -> forgot / reset
-> the OLD cookie is revoked -> new password works.

Nothing is overridden except the database (in-memory) and the email backend (console backend in tmp_path).
The only direct DB writes are the "world" the flow needs (academy, admin with a password) and the class,
session and student that Qurat ul Ain's seed would normally provide (there is no admin API for them in Sprint 1).
"""
from datetime import date, time

import pytest

from app.core.config import get_settings
from app.core.security import hash_password
from app.email.console import ConsoleEmailBackend
from app.email.service import EmailService, set_email_service
from app.models import Academy, Class, ClassSession, Enrollment, Role, User

ADMIN_EMAIL, ADMIN_PW = "admin@horizon.test", "AdminSecret123"
TUTOR_EMAIL = "new.tutor@horizon.test"
TUTOR_PW, TUTOR_NEW_PW = "TutorSecret123", "TutorSecret456"
SESSION_DAY = date(2026, 11, 3)  # a past Tuesday relative to the `today` we pass in below
TODAY = "2026-11-10"


@pytest.fixture()
def outbox(tmp_path):
    backend = ConsoleEmailBackend(tmp_path / "outbox")
    set_email_service(EmailService(backend))
    yield backend
    set_email_service(None)


@pytest.fixture()
def world(db_session):
    academy = Academy(name="Horizon Tutoring Academy")
    db_session.add(academy)
    db_session.flush()
    db_session.add(User(academy_id=academy.id, email=ADMIN_EMAIL, full_name="Nadia Farooq", role=Role.ACADEMY_ADMIN,
                        password_hash=hash_password(ADMIN_PW), email_verified=True))
    student = User(academy_id=academy.id, email="zain@horizon.test", full_name="Zain Malik", role=Role.STUDENT,
                   password_hash=hash_password("StudentSecret1"), email_verified=True)
    db_session.add(student)
    db_session.commit()
    return {"academy": academy, "student": student}


def _cookie(client) -> str | None:
    return client.cookies.get(get_settings().cookie_name)


def _login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def _give_class_to(db, world, tutor_email) -> int:
    """What the seed does for a demo tutor: one class, one past session, the student enrolled. Returns session id."""
    tutor = db.query(User).filter(User.email == tutor_email).one()
    cls = Class(academy_id=world["academy"].id, tutor_user_id=tutor.id, name="Math 101", subject="Mathematics",
                code="MATH-101", room="Room 2", start_date=date(2026, 9, 1))
    db.add(cls)
    db.flush()
    sess = ClassSession(class_id=cls.id, session_date=SESSION_DAY, start_time=time(9), end_time=time(10))
    db.add(sess)
    db.add(Enrollment(class_id=cls.id, student_user_id=world["student"].id, start_date=date(2026, 9, 1)))
    db.commit()
    return sess.id


def test_full_backend_flow(client, db_session, world, outbox):
    cookie_name = get_settings().cookie_name

    # 1. the admin logs in and invites a tutor
    r = _login(client, ADMIN_EMAIL, ADMIN_PW)
    assert r.status_code == 200 and r.json()["user"]["role"] == "academy_admin"
    r = client.post("/api/invitations", json={"email": TUTOR_EMAIL, "full_name": "Ayesha Malik", "role": "tutor"})
    assert r.status_code == 201, r.text
    token = outbox.latest(to=TUTOR_EMAIL, kind="invite")["meta"]["link"].split("token=")[1]

    # 2. the invitee is a different browser: no cookie of the admin
    client.cookies.clear()
    r = client.get(f"/api/invitations/{token}")
    assert r.status_code == 200 and r.json()["email"] == TUTOR_EMAIL and r.json()["role"] == "tutor"

    # 3. accept: user exists but is NOT logged in and NOT verified; an OTP mail was sent
    r = client.post(f"/api/invitations/{token}/accept", json={"password": TUTOR_PW, "confirm_password": TUTOR_PW})
    assert r.status_code == 201 and r.json()["otp_required"] is True
    assert _cookie(client) is None
    assert client.get("/api/auth/me").status_code == 401
    r = _login(client, TUTOR_EMAIL, TUTOR_PW)
    assert r.status_code == 403 and r.json()["error"]["code"] == "email_not_verified"
    assert _cookie(client) is None
    # the link is single use
    assert client.post(f"/api/invitations/{token}/accept",
                       json={"password": TUTOR_PW, "confirm_password": TUTOR_PW}).status_code == 410

    # 4. OTP: a wrong code is refused, the right one (from the outbox) verifies and logs in
    code = outbox.latest(to=TUTOR_EMAIL, kind="otp")["meta"]["otp"]
    wrong = "000000" if code != "000000" else "111111"
    r = client.post("/api/otp/verify", json={"email": TUTOR_EMAIL, "code": wrong})
    assert r.status_code == 422 and r.json()["error"]["code"] == "otp_invalid"
    assert _cookie(client) is None
    r = client.post("/api/otp/verify", json={"email": TUTOR_EMAIL, "code": code})
    assert r.status_code == 200, r.text
    assert r.json()["verified"] is True and r.json()["redirect_to"].startswith("/teacher")
    old_cookie = _cookie(client)
    assert old_cookie
    assert client.get("/api/auth/me").json()["email"] == TUTOR_EMAIL

    # 5. a normal login now works as well (same role, same academy) and the tutor dashboard answers
    client.cookies.clear()
    r = _login(client, TUTOR_EMAIL, TUTOR_PW)
    assert r.status_code == 200 and r.json()["redirect_to"].startswith("/teacher")
    r = client.get("/api/tutor/dashboard", params={"today": TODAY})
    assert r.status_code == 200
    assert r.json()["tutor_name"] == "Ayesha Malik" and r.json()["active_classes"] == 0
    # a tutor is not an admin: inviting is forbidden
    r = client.post("/api/invitations", json={"email": "x@horizon.test", "full_name": "X", "role": "tutor"})
    assert r.status_code == 403

    # 6. attendance on the tutor's own session
    sid = _give_class_to(db_session, world, TUTOR_EMAIL)
    assert client.get("/api/tutor/dashboard", params={"today": TODAY}).json()["active_classes"] == 1
    roster = client.get(f"/api/tutor/sessions/{sid}/attendance").json()
    assert roster["submitted"] is False and [x["name"] for x in roster["records"]] == ["Zain Malik"]
    marks = {"records": [{"student_id": roster["records"][0]["student_id"], "status": "present"}]}
    r = client.put(f"/api/tutor/sessions/{sid}/attendance", params={"today": TODAY}, json=marks)
    assert r.status_code == 200 and r.json()["submitted"] is True and r.json()["present"] == 1
    hist = client.get(f"/api/tutor/sessions/{sid}/attendance/history").json()["history"]
    assert len(hist) == 1 and hist[0]["changed_by"] == "Ayesha Malik" and hist[0]["previous_status"] is None

    # 7. forgot password from a fresh browser, link from the outbox, reset
    client.cookies.clear()
    assert client.post("/api/auth/forgot-password", json={"email": TUTOR_EMAIL}).status_code == 202
    link = outbox.latest(to=TUTOR_EMAIL, kind="password_reset")["meta"]["link"]
    reset_token = link.split("token=")[1]
    assert client.get(f"/api/auth/reset-password/{reset_token}").json() == {"valid": True}
    r = client.post("/api/auth/reset-password",
                    json={"token": reset_token, "password": TUTOR_NEW_PW, "confirm_password": TUTOR_NEW_PW})
    assert r.status_code == 200, r.text
    # the reset link is single use
    assert client.get(f"/api/auth/reset-password/{reset_token}").status_code == 410

    # 8. the cookie from step 4 is revoked everywhere, not only on /me
    client.cookies.set(cookie_name, old_cookie)
    for path in ("/api/auth/me", "/api/tutor/dashboard", f"/api/tutor/sessions/{sid}/attendance"):
        r = client.get(path)
        assert r.status_code == 401 and r.json()["error"]["code"] == "session_revoked", path
    r = client.put(f"/api/tutor/sessions/{sid}/attendance", params={"today": TODAY}, json=marks)
    assert r.status_code == 401 and r.json()["error"]["code"] == "session_revoked"

    # 9. old password is dead, new password works, and the data is still there
    client.cookies.clear()
    assert _login(client, TUTOR_EMAIL, TUTOR_PW).status_code == 401
    assert _login(client, TUTOR_EMAIL, TUTOR_NEW_PW).status_code == 200
    assert client.get("/api/auth/me").status_code == 200
    assert client.get(f"/api/tutor/sessions/{sid}/attendance").json()["present"] == 1

    # 10. the admin's own session was not touched by the tutor's reset
    client.cookies.clear()
    assert _login(client, ADMIN_EMAIL, ADMIN_PW).status_code == 200
    assert client.get("/api/auth/me").status_code == 200


def test_reset_before_otp_verification_still_gives_a_valid_cookie(client, world, outbox):
    """Order variant: the invitee resets the password BEFORE finishing the OTP step; the cookie that the OTP
    verify issues afterwards must be valid because it carries the new password stamp."""
    client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PW})
    client.post("/api/invitations", json={"email": TUTOR_EMAIL, "full_name": "Ayesha Malik", "role": "tutor"})
    token = outbox.latest(to=TUTOR_EMAIL, kind="invite")["meta"]["link"].split("token=")[1]
    client.cookies.clear()
    client.post(f"/api/invitations/{token}/accept", json={"password": TUTOR_PW, "confirm_password": TUTOR_PW})
    assert client.post("/api/auth/forgot-password", json={"email": TUTOR_EMAIL}).status_code == 202
    rtok = outbox.latest(to=TUTOR_EMAIL, kind="password_reset")["meta"]["link"].split("token=")[1]
    assert client.post("/api/auth/reset-password", json={"token": rtok, "password": TUTOR_NEW_PW,
                                                         "confirm_password": TUTOR_NEW_PW}).status_code == 200
    code = outbox.latest(to=TUTOR_EMAIL, kind="otp")["meta"]["otp"]
    r = client.post("/api/otp/verify", json={"email": TUTOR_EMAIL, "code": code})
    assert r.status_code == 200
    assert client.get("/api/auth/me").status_code == 200
    assert _login(client, TUTOR_EMAIL, TUTOR_NEW_PW).status_code == 200


def test_other_tutor_and_other_academy_are_kept_out_of_the_new_tutors_session(client, db_session, world, outbox):
    """Authorization at the end of the same flow: 403 for a colleague, 404 for another academy."""
    client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PW})
    client.post("/api/invitations", json={"email": TUTOR_EMAIL, "full_name": "Ayesha Malik", "role": "tutor"})
    token = outbox.latest(to=TUTOR_EMAIL, kind="invite")["meta"]["link"].split("token=")[1]
    client.cookies.clear()
    client.post(f"/api/invitations/{token}/accept", json={"password": TUTOR_PW, "confirm_password": TUTOR_PW})
    client.post("/api/otp/verify", json={"email": TUTOR_EMAIL, "code": outbox.latest(to=TUTOR_EMAIL, kind="otp")["meta"]["otp"]})
    sid = _give_class_to(db_session, world, TUTOR_EMAIL)

    # colleague in the same academy
    db_session.add(User(academy_id=world["academy"].id, email="colleague@horizon.test", full_name="Imran Q",
                        role=Role.TUTOR, password_hash=hash_password("Colleague123"), email_verified=True))
    other = Academy(name="Northside Tutors")
    db_session.add(other)
    db_session.flush()
    db_session.add(User(academy_id=other.id, email="omar@northside.test", full_name="Omar S", role=Role.TUTOR,
                        password_hash=hash_password("Northside123"), email_verified=True))
    db_session.commit()

    client.cookies.clear()
    _login(client, "colleague@horizon.test", "Colleague123")
    for suffix in ("", "/attendance", "/attendance/history"):
        r = client.get(f"/api/tutor/sessions/{sid}{suffix}")
        assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden", suffix
    r = client.put(f"/api/tutor/sessions/{sid}/attendance", params={"today": TODAY},
                   json={"records": [{"student_id": world["student"].id, "status": "absent"}]})
    assert r.status_code == 403

    client.cookies.clear()
    _login(client, "omar@northside.test", "Northside123")
    for suffix in ("", "/attendance", "/attendance/history"):
        r = client.get(f"/api/tutor/sessions/{sid}{suffix}")
        assert r.status_code == 404 and r.json()["error"]["code"] == "not_found", suffix
