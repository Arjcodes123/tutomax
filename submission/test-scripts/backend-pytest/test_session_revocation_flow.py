"""S1-16 (Javeria side): the reset flow revokes old sessions, OTP verify issues a stamped cookie, per-IP limits."""
from app.core.config import get_settings
from app.core.security import create_session_token, hash_password
from app.email.console import ConsoleEmailBackend
from app.email.service import EmailService, set_email_service
from app.models import Academy, Role, User
from app.otp.service import send_otp
import pytest

EMAIL = "sara@horizon.test"
OLD, NEW = "OldSecret123", "NewSecret123"


@pytest.fixture()
def outbox(tmp_path):
    backend = ConsoleEmailBackend(tmp_path / "outbox")
    set_email_service(EmailService(backend))
    yield backend
    set_email_service(None)


@pytest.fixture()
def user(db_session):
    a = Academy(name="Horizon Tutoring Academy")
    db_session.add(a)
    db_session.flush()
    u = User(academy_id=a.id, email=EMAIL, full_name="Sara Khan", role=Role.TUTOR,
             password_hash=hash_password(OLD), email_verified=True)
    db_session.add(u)
    db_session.commit()
    return u


def _login(client, pw):
    return client.post("/api/auth/login", json={"email": EMAIL, "password": pw})


def _reset_via_email(client, outbox):
    client.post("/api/auth/forgot-password", json={"email": EMAIL})
    token = outbox.latest(to=EMAIL, kind="password_reset")["meta"]["link"].split("token=")[1]
    return client.post("/api/auth/reset-password", json={"token": token, "password": NEW, "confirm_password": NEW})


def test_reset_sets_password_changed_at(client, db_session, user, outbox):
    assert user.password_changed_at is None
    assert _reset_via_email(client, outbox).status_code == 200
    db_session.refresh(user)
    assert user.password_changed_at is not None


def test_old_cookie_is_dead_after_reset_and_new_login_works(client, db_session, user, outbox):
    assert _login(client, OLD).status_code == 200
    old_cookie = client.cookies.get(get_settings().cookie_name)
    assert client.get("/api/auth/me").status_code == 200

    from fastapi.testclient import TestClient
    from app.main import app
    other = TestClient(app)  # "another device" does the reset
    assert _reset_via_email(other, outbox).status_code == 200

    client.cookies.set(get_settings().cookie_name, old_cookie)
    r = client.get("/api/auth/me")
    assert r.status_code == 401 and r.json()["error"]["code"] == "session_revoked"

    client.cookies.clear()
    assert _login(client, NEW).status_code == 200
    assert client.get("/api/auth/me").status_code == 200


def test_validation_error_on_reset_does_not_revoke(client, db_session, user, outbox):
    assert _login(client, OLD).status_code == 200
    client.post("/api/auth/forgot-password", json={"email": EMAIL})
    token = outbox.latest(to=EMAIL, kind="password_reset")["meta"]["link"].split("token=")[1]
    bad = client.post("/api/auth/reset-password", json={"token": token, "password": "short", "confirm_password": "short"})
    assert bad.status_code == 422
    db_session.refresh(user)
    assert user.password_changed_at is None
    assert client.get("/api/auth/me").status_code == 200


def test_otp_verify_cookie_survives_an_earlier_password_change(client, db_session, user, outbox):
    """Invited user: reset password first, then verify OTP. The OTP cookie must carry the stamp (not pwd=0)."""
    user.email_verified = False
    db_session.commit()
    assert _reset_via_email(client, outbox).status_code == 200
    send_otp(db_session, user, EmailService(outbox))
    code = outbox.latest(to=EMAIL, kind="otp")["meta"]["otp"]
    r = client.post("/api/otp/verify", json={"email": EMAIL, "code": code})
    assert r.status_code == 200
    assert client.get("/api/auth/me").status_code == 200  # create_session_token(user.id) would give 401 here


def test_plain_create_session_token_is_revoked_after_reset(client, db_session, user, outbox):
    """Documents why otp/router.py must use session_token_for."""
    assert _reset_via_email(client, outbox).status_code == 200
    client.cookies.set(get_settings().cookie_name, create_session_token(user.id))
    assert client.get("/api/auth/me").status_code == 401


def test_forgot_password_ip_limit_after_10(client, user, outbox):
    codes = [client.post("/api/auth/forgot-password", json={"email": f"x{i}@nowhere.test"}).status_code
             for i in range(10)]
    assert codes == [202] * 10
    r = client.post("/api/auth/forgot-password", json={"email": EMAIL})
    assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"
    assert int(r.headers["Retry-After"]) > 0


def test_ip_limit_body_is_same_for_known_and_unknown_email(client, user, outbox):
    for i in range(10):
        client.post("/api/auth/forgot-password", json={"email": f"x{i}@nowhere.test"})
    a = client.post("/api/auth/forgot-password", json={"email": EMAIL})
    b = client.post("/api/auth/forgot-password", json={"email": "ghost@nowhere.test"})
    assert a.status_code == b.status_code == 429 and a.json() == b.json()


def test_otp_resend_ip_limit_after_10(client, outbox):
    for _ in range(10):
        assert client.post("/api/otp/resend", json={"email": "ghost@nowhere.test"}).status_code == 202
    r = client.post("/api/otp/resend", json={"email": "ghost@nowhere.test"})
    assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"


def test_otp_verify_ip_limit_after_20_across_different_emails(client, outbox):
    for i in range(20):
        r = client.post("/api/otp/verify", json={"email": f"g{i}@nowhere.test", "code": "000000"})
        assert r.status_code == 422
    r = client.post("/api/otp/verify", json={"email": "g99@nowhere.test", "code": "000000"})
    assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"


def test_ip_limits_are_per_endpoint_and_can_be_disabled(client, outbox, monkeypatch):
    for _ in range(10):
        client.post("/api/otp/resend", json={"email": "ghost@nowhere.test"})
    assert client.post("/api/auth/forgot-password", json={"email": "ghost@nowhere.test"}).status_code == 202
    monkeypatch.setenv("TUTOMAX_DISABLE_IP_LIMITS", "1")
    assert client.post("/api/otp/resend", json={"email": "ghost@nowhere.test"}).status_code == 202
