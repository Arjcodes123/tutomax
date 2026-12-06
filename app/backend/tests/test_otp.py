"""S1-06 OTP tests. The OTP is read back from the console outbox, exactly like a teammate would in dev."""
from datetime import timedelta

import pytest

from app.email.console import ConsoleEmailBackend
from app.email.service import EmailService, set_email_service
from app.models import Academy, OtpCode, Role, User
from app.models.base_mixins import utcnow
from app.otp import service as otp_service
from app.otp.service import MAX_ATTEMPTS, send_otp


@pytest.fixture()
def outbox(tmp_path):
    backend = ConsoleEmailBackend(tmp_path / "outbox")
    set_email_service(EmailService(backend))
    yield backend
    set_email_service(None)


@pytest.fixture(autouse=True)
def _clear_fake_attempts():
    otp_service.reset_fake_attempts()
    yield


@pytest.fixture()
def user(db_session, outbox):
    a = Academy(name="Horizon Tutoring Academy")
    db_session.add(a)
    db_session.flush()
    u = User(academy_id=a.id, email="sara@horizon.test", full_name="Sara Khan", role=Role.TUTOR,
             password_hash="x", email_verified=False)
    db_session.add(u)
    db_session.commit()
    send_otp(db_session, u, EmailService(outbox))
    return u


def _code(outbox):
    return outbox.latest(to="sara@horizon.test", kind="otp")["meta"]["otp"]


def _wrong(code):
    return "000000" if code != "000000" else "111111"


def _age_latest(db, minutes=0, seconds=0):
    """Pretend the newest code was created earlier."""
    otp = db.query(OtpCode).order_by(OtpCode.id.desc()).first()
    otp.created_at = utcnow() - timedelta(minutes=minutes, seconds=seconds)
    db.commit()
    return otp


def test_code_is_six_digits_and_stored_hashed(db_session, user, outbox):
    code = _code(outbox)
    assert len(code) == 6 and code.isdigit()
    row = db_session.query(OtpCode).one()
    assert code not in row.code_hash and len(row.code_hash) == 64


def test_verify_success_marks_email_verified(client, db_session, user, outbox):
    r = client.post("/api/otp/verify", json={"email": "Sara@Horizon.test", "code": _code(outbox)})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["verified"] is True and body["redirect_to"] == "/teacher/dashboard"
    assert body["user"]["email"] == "sara@horizon.test" and body["user"]["academy_name"] == "Horizon Tutoring Academy"
    db_session.refresh(user)
    assert user.email_verified is True
    # code cannot be reused
    again = client.post("/api/otp/verify", json={"email": "sara@horizon.test", "code": _code(outbox)})
    assert again.status_code == 422


def test_wrong_code_counts_attempts(client, user, outbox):
    bad = _wrong(_code(outbox))
    r = client.post("/api/otp/verify", json={"email": user.email, "code": bad})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "otp_invalid" and r.json()["error"]["attempts_left"] == MAX_ATTEMPTS - 1


def test_lockout_after_max_attempts_even_with_right_code(client, user, outbox):
    code, bad = _code(outbox), _wrong(_code(outbox))
    for _ in range(MAX_ATTEMPTS):
        client.post("/api/otp/verify", json={"email": user.email, "code": bad})
    r = client.post("/api/otp/verify", json={"email": user.email, "code": code})
    assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"
    assert "retry_after_seconds" in r.json()["error"]


def test_expired_code_answers_like_unknown_email(client, db_session, user, outbox):
    """S1-16: no 410 any more, it would reveal that the account exists. The UI offers Resend on any miss."""
    code = _code(outbox)
    otp = db_session.query(OtpCode).one()
    otp.expires_at = utcnow() - timedelta(seconds=1)
    db_session.commit()
    r = client.post("/api/otp/verify", json={"email": user.email, "code": code})
    ghost = client.post("/api/otp/verify", json={"email": "ghost2@nowhere.test", "code": code})
    assert r.status_code == 422 and r.json() == ghost.json()
    assert r.json()["error"]["code"] == "otp_invalid" and r.json()["error"]["attempts_left"] == MAX_ATTEMPTS - 1


def test_unknown_email_looks_like_wrong_code(client, outbox):
    r = client.post("/api/otp/verify", json={"email": "nobody@x.test", "code": "123456"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "otp_invalid"


def test_resend_inside_cooldown_is_a_silent_202(client, user, outbox):
    """S1-16 (Abdul Rehman Javaid decision): same 202 body as an unknown email, nothing sent."""
    before = len(outbox.list_messages(to=user.email, kind="otp"))
    r = client.post("/api/otp/resend", json={"email": user.email})
    ghost = client.post("/api/otp/resend", json={"email": "ghost@x.test"})
    assert r.status_code == ghost.status_code == 202 and r.json() == ghost.json() == {"resend_available_in_seconds": 60}
    assert len(outbox.list_messages(to=user.email, kind="otp")) == before


def test_resend_after_cooldown_sends_new_code_and_cancels_old(client, db_session, user, outbox):
    old = _code(outbox)
    _age_latest(db_session, seconds=61)
    r = client.post("/api/otp/resend", json={"email": user.email})
    assert r.status_code == 202 and r.json() == {"resend_available_in_seconds": 60}
    new = _code(outbox)
    assert len(outbox.list_messages(to=user.email, kind="otp")) == 2
    if new != old:  # 1 in a million they collide
        assert client.post("/api/otp/verify", json={"email": user.email, "code": old}).status_code == 422
    assert client.post("/api/otp/verify", json={"email": user.email, "code": new}).status_code == 200


def test_resend_hourly_cap_is_silent(client, db_session, user, outbox):
    for _ in range(otp_service.MAX_SENDS_PER_HOUR - 1):  # fixture already sent one
        _age_latest(db_session, seconds=61)
        assert client.post("/api/otp/resend", json={"email": user.email}).status_code == 202
    assert len(outbox.list_messages(to=user.email, kind="otp")) == otp_service.MAX_SENDS_PER_HOUR
    _age_latest(db_session, seconds=61)
    r = client.post("/api/otp/resend", json={"email": user.email})
    assert r.status_code == 202 and r.json() == {"resend_available_in_seconds": 60}  # not 3000 s: no leak
    assert len(outbox.list_messages(to=user.email, kind="otp")) == otp_service.MAX_SENDS_PER_HOUR  # nothing sent


def test_resend_unknown_or_verified_email_is_silent(client, db_session, user, outbox):
    before = len(outbox.list_messages(kind="otp"))
    r = client.post("/api/otp/resend", json={"email": "ghost@x.test"})
    assert r.status_code == 202
    user.email_verified = True
    db_session.commit()
    assert client.post("/api/otp/resend", json={"email": user.email}).status_code == 202
    assert len(outbox.list_messages(kind="otp")) == before


def test_full_flow_invite_accept_verify(client, db_session, outbox):
    """Admin invites (via DB shortcut), tutor accepts, enters the OTP from the outbox."""
    from app.invites.deps import academy_admin_required
    from app.main import app
    a = Academy(name="Flow Academy")
    db_session.add(a)
    db_session.flush()
    admin = User(academy_id=a.id, email="boss@flow.test", full_name="Boss", role=Role.ACADEMY_ADMIN,
                 password_hash="x", email_verified=True)
    db_session.add(admin)
    db_session.commit()
    app.dependency_overrides[academy_admin_required] = lambda: admin
    try:
        client.post("/api/invitations", json={"email": "t@flow.test", "full_name": "T Tutor", "role": "tutor"})
    finally:
        app.dependency_overrides.pop(academy_admin_required, None)
    token = outbox.latest(to="t@flow.test", kind="invite")["meta"]["link"].split("token=")[1]
    assert client.post(f"/api/invitations/{token}/accept",
                       json={"password": "Passw0rdX", "confirm_password": "Passw0rdX",
                             "linkedin_url": "linkedin.com/in/example-ayesha"}).status_code == 201
    code = outbox.latest(to="t@flow.test", kind="otp")["meta"]["otp"]
    r = client.post("/api/otp/verify", json={"email": "t@flow.test", "code": code})
    assert r.status_code == 200 and r.json()["redirect_to"] == "/teacher/dashboard"
    # real session cookie from the OTP step works on /me (Abdul Rehman Javaid's auth)
    assert "tutomax_session" in r.cookies
    assert client.get("/api/auth/me").json()["email"] == "t@flow.test"
    assert "httponly" in r.headers["set-cookie"].lower()


def test_unknown_email_looks_like_a_real_first_miss(client, user, outbox):
    """No enumeration: an unknown email must answer like a known one that guessed wrong once."""
    ghost = client.post("/api/otp/verify", json={"email": "ghost@nowhere.test", "code": "123456"})
    real = client.post("/api/otp/verify", json={"email": "sara@horizon.test", "code": _wrong(_code(outbox))})
    assert ghost.status_code == real.status_code == 422
    assert ghost.json() == real.json()


def _shape(r):
    return r.status_code, r.json()["error"]["code"], r.json()["error"].get("attempts_left")


def test_deactivated_unverified_user_cannot_verify(client, db_session, user, outbox):
    code = _code(outbox)
    user.is_active = False
    db_session.commit()
    r = client.post("/api/otp/verify", json={"email": user.email, "code": code})
    assert r.status_code == 422 and r.json()["error"]["code"] == "otp_invalid"
    assert "set-cookie" not in r.headers
    db_session.refresh(user)
    assert user.email_verified is False


def test_deactivated_resend_is_silent(client, db_session, user, outbox):
    user.is_active = False
    db_session.commit()
    _age_latest(db_session, seconds=61)
    before = len(outbox.list_messages(kind="otp"))
    assert client.post("/api/otp/resend", json={"email": user.email}).status_code == 202
    assert len(outbox.list_messages(kind="otp")) == before


def test_known_and_unknown_emails_give_identical_sequences(client, db_session, user, outbox):
    """Seven wrong guesses in a row: statuses, codes and attempts_left must match step by step (incl. the lockout)."""
    bad = _wrong(_code(outbox))
    known = [_shape(client.post("/api/otp/verify", json={"email": user.email, "code": bad})) for _ in range(7)]
    ghost = [_shape(client.post("/api/otp/verify", json={"email": "ghost3@nowhere.test", "code": bad})) for _ in range(7)]
    assert known == ghost
    assert [k[0] for k in known] == [422] * 5 + [429] * 2


def test_known_user_without_a_live_code_matches_unknown_sequence(client, db_session, user, outbox):
    db_session.query(OtpCode).update({"consumed_at": utcnow()})
    db_session.commit()
    seq = lambda email: [_shape(client.post("/api/otp/verify", json={"email": email, "code": "123456"})) for _ in range(7)]
    assert seq(user.email) == seq("ghost4@nowhere.test")


def test_verified_user_matches_unknown(client, db_session, user, outbox):
    user.email_verified = True
    db_session.commit()
    r = client.post("/api/otp/verify", json={"email": user.email, "code": _code(outbox)})
    ghost = client.post("/api/otp/verify", json={"email": "ghost5@nowhere.test", "code": "123456"})
    assert r.json() == ghost.json() and r.status_code == 422


def test_attempt_counter_is_incremented_in_the_database(client, db_session, user, outbox):
    bad = _wrong(_code(outbox))
    for _ in range(3):
        client.post("/api/otp/verify", json={"email": user.email, "code": bad})
    db_session.expire_all()
    assert db_session.query(OtpCode).one().attempts == 3


def test_resend_answers_before_the_account_is_looked_at(db_session, user, outbox):
    """S2-23: nothing that differs between a known and an unknown address happens before the reply."""
    from fastapi import BackgroundTasks

    from app.email.service import get_email_service
    from app.otp.router import ResendBody, resend

    _age_latest(db_session, seconds=61)
    for email in (user.email, "ghost@x.test"):
        later = BackgroundTasks()
        body = resend(ResendBody(email=email), later, db_session, get_email_service())
        assert body == {"resend_available_in_seconds": 60} and len(later.tasks) == 1
    assert len(outbox.list_messages(kind="otp")) == 1 and db_session.query(OtpCode).count() == 1


def test_a_resend_failure_after_the_answer_is_only_logged(db_session, user, caplog):
    class Broken:
        def send_safe(self, message):
            raise RuntimeError("secret detail")

    _age_latest(db_session, seconds=61)
    otp_service.resend_otp_later(db_session.get_bind(), user.email, Broken())
    assert "code resend failed: RuntimeError" in caplog.text
    assert "secret detail" not in caplog.text and user.email not in caplog.text
