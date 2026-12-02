"""S2-04 Day 2: academy detail, suspend and reactivate (login and live sessions), admin invite resend, and the login
answer for an unfinished sign-up."""
from datetime import date, timedelta

import pytest

from app.email import EmailBackend, EmailError, EmailService, get_email_service
from app.main import app
from app.models import Academy, Class, Invitation, Role, User, UserStatus
from app.models.base_mixins import utcnow
from test_auth_api import PW, login, make_user
from test_platform import BODY, _boss, _mails, outbox  # noqa: F401  (outbox is a fixture)

SUSPENDED = "academy_suspended"


def _code(r):
    return r.json()["error"]["code"]


def _academy(db, name="Horizon Tutoring Academy"):
    return db.query(Academy).filter_by(name=name).one()


def _post(client, academy_id, action, **kw):
    return client.post(f"/api/platform/academies/{academy_id}/{action}", **kw)


# ---- detail --------------------------------------------------------------------------------------------------------

def test_detail_counts_only_what_is_in_use(client, db_session):
    tutor = make_user(db_session)
    make_user(db_session, email="s1@horizon.test", role=Role.STUDENT)
    make_user(db_session, email="s2@horizon.test", role=Role.STUDENT, active=False)
    make_user(db_session, email="s3@horizon.test", role=Role.STUDENT, verified=False)
    waiting = make_user(db_session, email="t2@horizon.test")
    waiting.status = UserStatus.PENDING
    academy = _academy(db_session)
    for n, active in enumerate((True, True, False)):
        db_session.add(Class(academy_id=academy.id, tutor_user_id=tutor.id, name=f"C{n}", subject="S", code=f"C{n}",
                             start_date=date(2026, 9, 1), is_active=active))
    db_session.commit()
    _boss(db_session, client)
    r = client.get(f"/api/platform/academies/{academy.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert (body["class_count"], body["student_count"], body["tutor_count"], body["user_count"]) == (2, 1, 1, 5)
    assert body["name"] == academy.name and body["join_code"] == academy.join_code and body["admin"] is None


@pytest.mark.parametrize("method,suffix", [("get", ""), ("post", "/suspend"), ("post", "/reactivate"),
                                           ("post", "/admin-invitation")])
def test_new_routes_are_platform_admin_only_and_404_unknown_ids(client, db_session, outbox, method, suffix):
    make_user(db_session, email="x@horizon.test", role=Role.ACADEMY_ADMIN)
    academy = _academy(db_session)
    body = {"json": {"email": "a@new.test", "full_name": "A"}} if suffix == "/admin-invitation" else {}
    path = f"/api/platform/academies/{academy.id}{suffix}"
    assert getattr(client, method)(path, **body).status_code == 401
    login(client, "x@horizon.test")
    r = getattr(client, method)(path, **body)
    assert r.status_code == 403 and _code(r) == "forbidden"  # not even for their own academy
    assert academy.is_active and _mails(outbox) == []
    client.cookies.clear()
    _boss(db_session, client)
    assert getattr(client, method)(f"/api/platform/academies/999{suffix}", **body).status_code == 404
    for bad in ("0", str(10**30), "abc"):
        assert getattr(client, method)(f"/api/platform/academies/{bad}{suffix}", **body).status_code == 422


# ---- suspend and reactivate ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("role", [Role.ACADEMY_ADMIN, Role.TUTOR, Role.PARENT, Role.STUDENT])
def test_suspension_ends_live_sessions_and_blocks_login_until_reactivated(client, db_session, role):
    make_user(db_session, email="u@horizon.test", role=role)
    academy_id = _academy(db_session).id
    assert login(client, "u@horizon.test").status_code == 200
    user_cookie = dict(client.cookies)

    client.cookies.clear()
    _boss(db_session, client)
    r = _post(client, academy_id, "suspend")
    assert r.status_code == 200 and r.json()["is_active"] is False
    assert _post(client, academy_id, "suspend").json()["is_active"] is False  # again: no change, no error
    assert db_session.query(User).count() == 2  # nothing deleted

    client.cookies.clear()
    client.cookies.update(user_cookie)
    for path in ("/api/auth/me", "/api/tutor/dashboard", "/api/admin/students"):
        r = client.get(path)
        assert r.status_code == 403 and _code(r) == SUSPENDED, path
        assert "set-cookie" not in r.headers
    assert client.post("/api/invitations", json={"email": "n@horizon.test", "full_name": "N",
                                                 "role": "tutor"}).status_code == 403
    client.cookies.clear()
    r = login(client, "u@horizon.test")
    assert r.status_code == 403 and _code(r) == SUSPENDED and "set-cookie" not in r.headers
    assert "Horizon" not in r.text
    wrong = login(client, "u@horizon.test", password="Wrong-pass-9")
    assert wrong.status_code == 401  # a guesser learns nothing about the academy

    assert login(client, "boss@tutomax.test").status_code == 200
    assert _post(client, academy_id, "reactivate").json()["is_active"] is True
    client.cookies.clear()
    client.cookies.update(user_cookie)
    assert client.get("/api/auth/me").status_code == 200  # the old session works again


def test_suspension_leaves_other_academies_and_logout_alone(client, db_session):
    make_user(db_session, email="u@horizon.test")  # makes the Horizon academy
    other = Academy(name="Other")
    db_session.add(other)
    db_session.commit()
    db_session.add(User(academy_id=other.id, email="o@other.test", full_name="O", role=Role.TUTOR,
                        password_hash=db_session.query(User).first().password_hash, email_verified=True))
    db_session.commit()
    horizon = _academy(db_session)
    horizon.is_active = False
    db_session.commit()
    assert login(client, "o@other.test").status_code == 200
    assert client.post("/api/auth/logout").status_code == 204


def test_pending_tutor_of_a_suspended_academy_learns_nothing(client, db_session):
    waiting = make_user(db_session, email="w@horizon.test")
    waiting.status = UserStatus.PENDING
    _academy(db_session).is_active = False
    db_session.commit()
    r = login(client, "w@horizon.test")
    assert r.status_code == 200 and r.json()["redirect_to"] == "/pending"
    assert client.get("/api/auth/me").json()["academy_name"] is None
    assert _code(client.get("/api/tutor/dashboard")) == "account_pending"


def test_invitation_of_a_suspended_academy_waits_for_reactivation(client, db_session, outbox):
    _boss(db_session, client)
    academy_id = client.post("/api/platform/academies", json=BODY).json()["academy"]["id"]
    token = _mails(outbox)[0]["meta"]["link"].split("token=")[1]
    _post(client, academy_id, "suspend")
    accept = {"password": PW, "confirm_password": PW}
    for r in (client.get(f"/api/invitations/{token}"), client.post(f"/api/invitations/{token}/accept", json=accept)):
        assert r.status_code == 403 and _code(r) == SUSPENDED
        assert "Crescent" not in r.text
    assert db_session.query(User).count() == 1 and db_session.query(Invitation).one().used_at is None
    _post(client, academy_id, "reactivate")
    assert client.post(f"/api/invitations/{token}/accept", json=accept).status_code == 201


def test_otp_verify_starts_no_session_for_a_suspended_academy(client, db_session, outbox):
    _boss(db_session, client)
    academy_id = client.post("/api/platform/academies", json=BODY).json()["academy"]["id"]
    token = _mails(outbox)[0]["meta"]["link"].split("token=")[1]
    client.post(f"/api/invitations/{token}/accept", json={"password": PW, "confirm_password": PW})
    code = [m for m in _mails(outbox) if m["meta"].get("otp")][-1]["meta"]["otp"]
    _post(client, academy_id, "suspend")
    client.cookies.clear()
    r = client.post("/api/otp/verify", json={"email": "head@crescent.test", "code": code})
    assert r.status_code == 403 and _code(r) == SUSPENDED and "set-cookie" not in r.headers


# ---- admin invitation resend ----------------------------------------------------------------------------------------

def test_resend_replaces_an_expired_invite_also_to_a_corrected_address(client, db_session, outbox):
    _boss(db_session, client)
    academy_id = client.post("/api/platform/academies", json=BODY).json()["academy"]["id"]
    old_token = _mails(outbox)[0]["meta"]["link"].split("token=")[1]
    db_session.query(Invitation).one().expires_at = utcnow() - timedelta(minutes=1)
    db_session.commit()
    assert client.get(f"/api/platform/academies/{academy_id}").json()["admin"]["state"] == "invite_expired"

    r = _post(client, academy_id, "admin-invitation",
              json={"email": " Right@Crescent.Test ", "full_name": " Hina S "})
    assert r.status_code == 201, r.text
    assert r.json()["admin_invitation"]["email"] == "right@crescent.test" and r.json()["invitation_email_sent"]
    assert client.get(f"/api/platform/academies/{academy_id}").json()["admin"] == {
        "full_name": "Hina S", "email": "right@crescent.test", "state": "invited"}
    new_mail = [m for m in _mails(outbox) if m["to"] == "right@crescent.test"][0]
    assert client.get(f"/api/invitations/{old_token}").status_code == 410
    assert client.get(f"/api/invitations/{new_mail['meta']['link'].split('token=')[1]}").status_code == 200


def test_resend_is_refused_when_it_should_be(client, db_session, outbox):
    make_user(db_session)  # takes tutor@horizon.test
    _boss(db_session, client)
    academy_id = client.post("/api/platform/academies", json=BODY).json()["academy"]["id"]
    ok = {"email": "head@crescent.test", "full_name": "Hina"}
    r = _post(client, academy_id, "admin-invitation", json={**ok, "email": "tutor@horizon.test"})
    assert r.status_code == 409 and _code(r) == "email_exists"
    for bad in ({**ok, "email": "nope"}, {**ok, "full_name": "  "}, {}):
        assert _post(client, academy_id, "admin-invitation", json=bad).status_code == 422
    _post(client, academy_id, "suspend")
    r = _post(client, academy_id, "admin-invitation", json=ok)
    assert r.status_code == 409 and _code(r) == "academy_inactive"
    _post(client, academy_id, "reactivate")
    db_session.add(User(academy_id=academy_id, email="head@crescent.test", full_name="Hina", role=Role.ACADEMY_ADMIN))
    db_session.commit()
    r = _post(client, academy_id, "admin-invitation", json={**ok, "email": "second@crescent.test"})
    assert r.status_code == 409 and _code(r) == "admin_exists"
    assert len(_mails(outbox)) == 1


def test_an_address_with_an_open_invitation_cannot_start_a_second_admin_link(client, db_session, outbox):
    _boss(db_session, client)
    first = client.post("/api/platform/academies", json=BODY).json()["academy"]["id"]
    r = client.post("/api/platform/academies", json={**BODY, "name": "Second Academy"})
    assert r.status_code == 409 and _code(r) == "email_exists" and "open invitation" in r.json()["error"]["message"]
    assert db_session.query(Academy).filter_by(name="Second Academy").count() == 0
    other = client.post("/api/platform/academies",
                        json={**BODY, "name": "Second Academy", "admin_email": "two@crescent.test"}).json()
    body = {"email": "head@crescent.test", "full_name": "Hina"}
    r = _post(client, other["academy"]["id"], "admin-invitation", json=body)
    assert r.status_code == 409 and _code(r) == "email_exists"
    assert _post(client, first, "admin-invitation", json=body).status_code == 201  # its own link may be sent again
    for invite in db_session.query(Invitation).filter_by(email="head@crescent.test"):
        invite.expires_at = utcnow() - timedelta(minutes=1)
    db_session.commit()
    r = _post(client, other["academy"]["id"], "admin-invitation", json=body)  # an expired link blocks nothing
    assert r.status_code == 201


def test_a_failed_resend_keeps_the_earlier_link(client, db_session, outbox):
    _boss(db_session, client)
    academy_id = client.post("/api/platform/academies", json=BODY).json()["academy"]["id"]
    old_token = _mails(outbox)[0]["meta"]["link"].split("token=")[1]

    class Down(EmailBackend):
        def send(self, message):
            raise EmailError("provider down")

    app.dependency_overrides[get_email_service] = lambda: EmailService(Down())
    r = _post(client, academy_id, "admin-invitation", json={"email": "head@crescent.test", "full_name": "Hina"})
    assert r.status_code == 201 and r.json()["invitation_email_sent"] is False
    assert client.get(f"/api/invitations/{old_token}").status_code == 200


# ---- unfinished sign-up at login (contract 10.1)--------------------------------------------------------------------

def test_unfinished_sign_up_answers_like_a_wrong_password_including_the_lockout(client, db_session):
    waiting = make_user(db_session, email="w@horizon.test", verified=False)
    waiting.status = UserStatus.PENDING
    db_session.commit()
    answers = [login(client, "w@horizon.test") for _ in range(6)]
    unknown = [login(client, "nobody@horizon.test") for _ in range(6)]
    assert [r.status_code for r in answers] == [r.status_code for r in unknown] == [401] * 5 + [429]
    assert answers[0].json() == unknown[0].json()


def test_invited_but_unverified_account_still_goes_to_the_code_step(client, db_session):
    make_user(db_session, email="i@horizon.test", verified=False)
    r = login(client, "i@horizon.test")
    assert r.status_code == 403 and _code(r) == "email_not_verified"
