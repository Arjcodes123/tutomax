"""S1-07 forgot / reset password tests. The link is read back from the console outbox, like a teammate would."""
from datetime import timedelta

import pytest

from app.core.security import verify_password
from app.email.console import ConsoleEmailBackend
from app.email.service import EmailService, set_email_service
from app.models import Academy, PasswordResetToken, Role, User
from app.models.base_mixins import utcnow
from app.password_reset.service import MAX_LINKS_PER_HOUR

EMAIL = "sara@horizon.test"
GOOD = "NewSecret123"


@pytest.fixture()
def outbox(tmp_path):
    backend = ConsoleEmailBackend(tmp_path / "outbox")
    set_email_service(EmailService(backend))
    yield backend
    set_email_service(None)


@pytest.fixture()
def user(db_session):
    from app.core.security import hash_password
    a = Academy(name="Horizon Tutoring Academy")
    db_session.add(a)
    db_session.flush()
    u = User(academy_id=a.id, email=EMAIL, full_name="Sara Khan", role=Role.TUTOR,
             password_hash=hash_password("OldSecret123"), email_verified=True)
    db_session.add(u)
    db_session.commit()
    return u


def _forgot(client, email=EMAIL):
    return client.post("/api/auth/forgot-password", json={"email": email})


def _token(outbox, to=EMAIL):
    return outbox.latest(to=to, kind="password_reset")["meta"]["link"].split("token=")[1]


def _reset(client, token, pw=GOOD, confirm=None):
    return client.post("/api/auth/reset-password",
                       json={"token": token, "password": pw, "confirm_password": confirm or pw})


def test_forgot_sends_link_and_stores_only_hash(client, db_session, user, outbox):
    r = _forgot(client)
    assert r.status_code == 202 and r.json() == {"message": "Reset link emailed"}
    msg = outbox.latest(to=EMAIL, kind="password_reset")
    assert msg["meta"]["link"].startswith("http://localhost:5173/reset-password?token=")
    token = _token(outbox)
    row = db_session.query(PasswordResetToken).one()
    assert token not in row.token_hash and len(row.token_hash) == 64
    assert row.used_at is None
    assert timedelta(hours=23, minutes=59) < row.expires_at.replace(tzinfo=utcnow().tzinfo) - utcnow() <= timedelta(hours=24)


def test_no_enumeration_same_answer_for_unknown_email(client, db_session, user, outbox):
    known = _forgot(client)
    unknown = _forgot(client, "nobody@nowhere.test")
    assert (known.status_code, known.json()) == (unknown.status_code, unknown.json())
    assert outbox.latest(to="nobody@nowhere.test", kind="password_reset") is None
    assert db_session.query(PasswordResetToken).count() == 1


def test_email_is_case_and_space_insensitive(client, user, outbox):
    assert _forgot(client, "  Sara@Horizon.TEST ").status_code == 202
    assert outbox.latest(to=EMAIL, kind="password_reset") is not None


def test_disabled_account_gets_no_link_but_same_answer(client, db_session, user, outbox):
    user.is_active = False
    db_session.commit()
    assert _forgot(client).status_code == 202
    assert outbox.latest(to=EMAIL, kind="password_reset") is None


def test_malformed_body_is_422(client):
    r = client.post("/api/auth/forgot-password", json={})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_check_token(client, user, outbox):
    _forgot(client)
    r = client.get(f"/api/auth/reset-password/{_token(outbox)}")
    assert r.status_code == 200 and r.json() == {"valid": True}
    bad = client.get("/api/auth/reset-password/nonsense")
    assert bad.status_code == 410 and bad.json()["error"]["code"] == "invalid_link"


def test_reset_changes_password_and_login_works(client, db_session, user, outbox):
    _forgot(client)
    r = _reset(client, _token(outbox))
    assert r.status_code == 200 and r.json() == {"message": "Password updated"}
    db_session.refresh(user)
    assert user.password_hash.startswith("$argon2") and verify_password(GOOD, user.password_hash)
    assert not verify_password("OldSecret123", user.password_hash)
    old = client.post("/api/auth/login", json={"email": EMAIL, "password": "OldSecret123"})
    assert old.status_code == 401
    new = client.post("/api/auth/login", json={"email": EMAIL, "password": GOOD})
    assert new.status_code == 200 and "tutomax_session" in new.headers["set-cookie"]


def test_token_is_one_time_use(client, user, outbox):
    _forgot(client)
    token = _token(outbox)
    assert _reset(client, token).status_code == 200
    again = _reset(client, token, pw="Another123")
    assert again.status_code == 410 and again.json()["error"]["code"] == "invalid_link"
    assert client.get(f"/api/auth/reset-password/{token}").status_code == 410


def test_expired_token_after_24_hours(client, db_session, user, outbox):
    _forgot(client)
    row = db_session.query(PasswordResetToken).one()
    row.expires_at = utcnow() - timedelta(seconds=1)
    db_session.commit()
    token = _token(outbox)
    assert client.get(f"/api/auth/reset-password/{token}").status_code == 410
    assert _reset(client, token).status_code == 410


def test_token_still_valid_just_before_24_hours(client, db_session, user, outbox):
    _forgot(client)
    row = db_session.query(PasswordResetToken).one()
    row.created_at = utcnow() - timedelta(hours=23, minutes=59)
    row.expires_at = row.created_at + timedelta(hours=24)
    db_session.commit()
    assert _reset(client, _token(outbox)).status_code == 200


def test_new_request_cancels_the_old_link(client, db_session, user, outbox):
    _forgot(client)
    first = _token(outbox)
    _forgot(client)
    second = _token(outbox)
    assert first != second
    assert _reset(client, first).status_code == 410
    assert _reset(client, second).status_code == 200


def test_successful_reset_cancels_other_open_links(client, db_session, user, outbox):
    _forgot(client)
    token = _token(outbox)
    db_session.add(PasswordResetToken(user_id=user.id, token_hash="f" * 64, expires_at=utcnow() + timedelta(hours=1)))
    db_session.commit()
    assert _reset(client, token).status_code == 200
    assert all(t.used_at is not None for t in db_session.query(PasswordResetToken))


@pytest.mark.parametrize("pw,confirm,field", [
    ("short1", "short1", "password"),
    ("allletters", "allletters", "password"),
    ("12345678", "12345678", "password"),
    (GOOD, GOOD + "x", "confirm_password"),
])
def test_validation_errors_do_not_burn_the_link(client, db_session, user, outbox, pw, confirm, field):
    _forgot(client)
    token = _token(outbox)
    r = _reset(client, token, pw=pw, confirm=confirm)
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "validation_error" and field in err["fields"]
    assert db_session.query(PasswordResetToken).one().used_at is None
    assert _reset(client, token).status_code == 200  # same link still works with a good password


def test_expired_link_wins_over_validation_error(client, user):
    r = _reset(client, "nonsense", pw="x", confirm="y")
    assert r.status_code == 410


def test_reset_for_user_disabled_after_request_is_refused(client, db_session, user, outbox):
    _forgot(client)
    user.is_active = False
    db_session.commit()
    assert _reset(client, _token(outbox)).status_code == 410
    db_session.refresh(user)
    assert verify_password("OldSecret123", user.password_hash)


def test_rate_limit_is_silent(client, db_session, user, outbox):
    for _ in range(MAX_LINKS_PER_HOUR + 2):
        assert _forgot(client).status_code == 202
    assert db_session.query(PasswordResetToken).count() == MAX_LINKS_PER_HOUR
    assert len(outbox.list_messages(to=EMAIL, kind="password_reset")) == MAX_LINKS_PER_HOUR


def test_unverified_invited_user_can_reset_and_still_needs_otp(client, db_session, user, outbox):
    user.email_verified = False
    db_session.commit()
    _forgot(client)
    assert _reset(client, _token(outbox)).status_code == 200
    r = client.post("/api/auth/login", json={"email": EMAIL, "password": GOOD})
    assert r.status_code == 403 and r.json()["error"]["code"] == "email_not_verified"


def test_email_body_never_contains_the_password(client, user, outbox):
    _forgot(client)
    body = outbox.latest(to=EMAIL, kind="password_reset")["body_text"]
    assert "OldSecret123" not in body and "token=" in body


def test_the_answer_goes_out_before_the_account_is_looked_at(db_session, user, outbox):
    """S2-23: nothing that differs between a known and an unknown address happens before the reply."""
    from fastapi import BackgroundTasks

    from app.password_reset.router import ForgotBody, forgot_password
    from app.email.service import get_email_service

    for email in (EMAIL, "nobody@horizon.test"):
        later = BackgroundTasks()
        forgot_password(ForgotBody(email=email), later, db_session, get_email_service())
        assert len(later.tasks) == 1
    assert outbox.list_messages() == [] and db_session.query(PasswordResetToken).count() == 0


def test_a_failure_after_the_answer_is_only_logged(db_session, caplog):
    from app.password_reset.service import request_reset_later

    class Broken:
        def send_safe(self, message):
            raise RuntimeError("secret detail")

    from app.core.security import hash_password
    academy = Academy(name="Log Academy")
    db_session.add(academy)
    db_session.flush()
    db_session.add(User(academy_id=academy.id, email=EMAIL, full_name="Sara Khan", role=Role.TUTOR,
                        password_hash=hash_password("OldSecret123"), email_verified=True))
    db_session.commit()
    request_reset_later(db_session.get_bind(), EMAIL, Broken())
    assert "password reset request failed: RuntimeError" in caplog.text
    assert "secret detail" not in caplog.text and EMAIL not in caplog.text
