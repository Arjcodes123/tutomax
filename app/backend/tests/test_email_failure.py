"""Day 8: a mail outage (EmailError) must not become a 500 at the invite, OTP and reset call sites (Javeria's open note).
The DB row is committed first, the failure is logged by kind only, and the user can ask again."""
import logging
from datetime import timedelta

import httpx
import pytest

from app.core.security import hash_password
from app.email import BrevoEmailBackend, EmailBackend, EmailError, build_backend, templates
from app.email.console import ConsoleEmailBackend
from app.email.service import EmailService, set_email_service
from app.invites.deps import academy_admin_required
from app.main import app
from app.models import Academy, Invitation, OtpCode, PasswordResetToken, Role, User
from app.otp.service import reset_fake_attempts

PW = "Secret123"
ACCEPT = {"password": PW, "confirm_password": PW,
          "linkedin_url": "linkedin.com/in/example-ayesha"}


class DownBackend(EmailBackend):
    def send(self, message):
        raise EmailError("provider down SECRET-DETAIL")


@pytest.fixture(autouse=True)
def _clear_memory_counters():
    reset_fake_attempts()
    yield
    reset_fake_attempts()


@pytest.fixture()
def mail(tmp_path):
    """Starts DOWN. mail.up() switches to a working console backend (the outage is over)."""
    class Ctl:
        outbox = ConsoleEmailBackend(tmp_path / "outbox")

        def up(self):
            set_email_service(EmailService(self.outbox))
    set_email_service(EmailService(DownBackend()))
    yield Ctl()
    set_email_service(None)


@pytest.fixture()
def admin(db_session):
    a = Academy(name="Horizon Tutoring Academy")
    db_session.add(a)
    db_session.flush()
    u = User(academy_id=a.id, email="admin@horizon.test", full_name="Sana Khan", role=Role.ACADEMY_ADMIN,
             password_hash="x", email_verified=True)
    db_session.add(u)
    db_session.commit()
    app.dependency_overrides[academy_admin_required] = lambda: u
    yield u
    app.dependency_overrides.pop(academy_admin_required, None)


def test_invite_survives_mail_outage_and_new_invite_works(client, db_session, admin, mail, caplog):
    caplog.set_level(logging.INFO, logger="tutomax.email")
    body = {"email": "new.tutor@horizon.test", "full_name": "Ayesha Malik", "role": "tutor"}
    r = client.post("/api/invitations", json=body)
    assert r.status_code == 201, r.text
    assert db_session.query(Invitation).count() == 1
    assert "email NOT sent kind=invite" in caplog.text
    assert r.json()["email_sent"] is False  # the admin is told
    mail.up()  # admin "resends" = invites again, the old link is cancelled
    assert client.post("/api/invitations", json=body).status_code == 201
    link = mail.outbox.latest(to=body["email"], kind="invite")["meta"]["link"]
    assert client.post(f"/api/invitations/{link.split('token=')[1]}/accept",
                       json=ACCEPT).status_code == 201


def test_accept_survives_outage_then_resend_delivers_the_code(client, db_session, admin, mail):
    mail.up()
    body = {"email": "new.tutor@horizon.test", "full_name": "Ayesha Malik", "role": "tutor"}
    client.post("/api/invitations", json=body)
    token = mail.outbox.latest(to=body["email"], kind="invite")["meta"]["link"].split("token=")[1]
    set_email_service(EmailService(DownBackend()))  # outage starts before the OTP mail
    r = client.post(f"/api/invitations/{token}/accept", json=ACCEPT)
    assert r.status_code == 201, r.text
    assert r.json() == {"email": body["email"], "otp_required": True, "email_sent": False}
    assert db_session.query(OtpCode).count() == 0  # a code nobody received is not kept
    assert mail.outbox.latest(to=body["email"], kind="otp") is None
    # outage over: Resend works at once, no 60 s wait for a code that never went out
    mail.up()
    assert client.post("/api/otp/resend", json={"email": body["email"]}).status_code == 202
    code = mail.outbox.latest(to=body["email"], kind="otp")["meta"]["otp"]
    assert client.post("/api/otp/verify", json={"email": body["email"], "code": code}).status_code == 200


def test_resend_during_outage_is_still_202(client, db_session, mail):
    a = Academy(name="A")
    db_session.add(a)
    db_session.flush()
    db_session.add(User(academy_id=a.id, email="sara@horizon.test", full_name="Sara", role=Role.TUTOR,
                        password_hash="x", email_verified=False))
    db_session.commit()
    r = client.post("/api/otp/resend", json={"email": "sara@horizon.test"})
    assert r.status_code == 202 and r.json() == {"resend_available_in_seconds": 60}
    assert db_session.query(OtpCode).count() == 0


def test_forgot_password_during_outage_same_202_and_works_after(client, db_session, mail, caplog):
    caplog.set_level(logging.INFO, logger="tutomax.email")
    a = Academy(name="A")
    db_session.add(a)
    db_session.flush()
    db_session.add(User(academy_id=a.id, email="sara@horizon.test", full_name="Sara", role=Role.TUTOR,
                        password_hash=hash_password("OldSecret123"), email_verified=True))
    db_session.commit()
    known = client.post("/api/auth/forgot-password", json={"email": "sara@horizon.test"})
    unknown = client.post("/api/auth/forgot-password", json={"email": "nobody@horizon.test"})
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()  # still no account enumeration
    assert db_session.query(PasswordResetToken).count() == 0
    assert "email NOT sent kind=password_reset" in caplog.text
    # logs carry the kind only: no address, no provider detail beyond the error text we raise
    assert "sara@horizon.test" not in caplog.text


def test_send_safe_returns_flag_and_does_not_swallow_other_errors(tmp_path):
    msg = templates.otp_email("a@example.com", "123456")
    assert EmailService(DownBackend()).send_safe(msg) is False
    assert EmailService(ConsoleEmailBackend(tmp_path)).send_safe(msg) is True

    class Boom(EmailBackend):
        def send(self, message):
            raise RuntimeError("bug")
    with pytest.raises(RuntimeError):
        EmailService(Boom()).send_safe(msg)


# ---- S2-20 (Sprint 2 Day 2): a failed send must cost the user nothing ------------------------------------------------

def _tutor(db_session, email="sara@horizon.test", verified=False):
    a = Academy(name="A")
    db_session.add(a)
    db_session.flush()
    u = User(academy_id=a.id, email=email, full_name="Sara", role=Role.TUTOR,
             password_hash=hash_password("OldSecret123"), email_verified=verified)
    db_session.add(u)
    db_session.commit()
    return u


def _age_codes(db_session, seconds):
    for row in db_session.query(OtpCode).all():
        row.created_at = row.created_at - timedelta(seconds=seconds)
    db_session.commit()


def _resend(client, email="sara@horizon.test"):
    assert client.post("/api/otp/resend", json={"email": email}).status_code == 202


def _verify(client, code, email="sara@horizon.test"):
    return client.post("/api/otp/verify", json={"email": email, "code": code})


def _token(message):
    return message["meta"]["link"].split("token=")[1]


def test_failed_resend_keeps_the_earlier_code(client, db_session, mail):
    _tutor(db_session)
    mail.up()
    _resend(client)
    code = mail.outbox.latest(kind="otp")["meta"]["otp"]
    _age_codes(db_session, 61)
    set_email_service(EmailService(DownBackend()))
    _resend(client)
    assert db_session.query(OtpCode).count() == 1
    assert _verify(client, code).status_code == 200


def test_failed_sends_do_not_use_up_the_hourly_code_cap(client, db_session, mail):
    _tutor(db_session)
    for _ in range(6):  # more than MAX_SENDS_PER_HOUR, no waiting in between
        _resend(client)
    mail.up()
    _resend(client)
    assert len(mail.outbox.list_messages(kind="otp")) == 1
    assert _verify(client, mail.outbox.latest(kind="otp")["meta"]["otp"]).status_code == 200


def test_successful_resend_still_cancels_the_earlier_code(client, db_session, mail):
    _tutor(db_session)
    mail.up()
    _resend(client)
    _age_codes(db_session, 61)
    _resend(client)
    rows = db_session.query(OtpCode).order_by(OtpCode.id).populate_existing().all()
    assert [r.consumed_at is None for r in rows] == [False, True]


def test_failed_resend_without_a_live_code_looks_like_an_unknown_email(client, db_session, mail):
    _tutor(db_session)
    seen = {}
    for email in ("sara@horizon.test", "nobody@horizon.test"):
        shapes = [_verify(client, "000000", email).json() for _ in range(3)]
        _resend(client, email)
        shapes.append(_verify(client, "000000", email).json())
        seen[email] = shapes
    assert seen["sara@horizon.test"] == seen["nobody@horizon.test"]


def test_failed_reset_mail_keeps_the_earlier_link_and_the_hourly_allowance(client, db_session, mail):
    _tutor(db_session, verified=True)

    def forgot():
        assert client.post("/api/auth/forgot-password", json={"email": "sara@horizon.test"}).status_code == 202

    mail.up()
    forgot()
    first = _token(mail.outbox.latest(kind="password_reset"))
    set_email_service(EmailService(DownBackend()))
    for _ in range(4):  # more than MAX_LINKS_PER_HOUR
        forgot()
    assert client.get(f"/api/auth/reset-password/{first}").status_code == 200
    assert db_session.query(PasswordResetToken).count() == 1
    mail.up()
    forgot()
    assert len(mail.outbox.list_messages(kind="password_reset")) == 2
    assert client.get(f"/api/auth/reset-password/{first}").status_code == 410  # the newer mail replaced it


def test_failed_reinvite_keeps_the_earlier_link(client, db_session, admin, mail):
    body = {"email": "new.tutor@horizon.test", "full_name": "Ayesha Malik", "role": "tutor"}
    mail.up()
    assert client.post("/api/invitations", json=body).json()["email_sent"] is True
    first = _token(mail.outbox.latest(kind="invite"))
    set_email_service(EmailService(DownBackend()))
    r = client.post("/api/invitations", json=body)
    assert r.status_code == 201 and r.json()["email_sent"] is False
    assert client.get(f"/api/invitations/{first}").status_code == 200
    mail.up()
    client.post("/api/invitations", json=body)
    assert client.get(f"/api/invitations/{first}").status_code == 410


def test_sign_up_during_outage_looks_the_same_and_resend_works_at_once(client, db_session, mail):
    _tutor(db_session, email="taken@horizon.test", verified=True)
    form = {"full_name": "Ali Raza", "password": PW, "confirm_password": PW,
            "linkedin_url": ACCEPT["linkedin_url"], "academy_code": db_session.query(Academy).one().join_code}
    new = client.post("/api/signup/tutor", json={**form, "email": "ali@horizon.test"})
    taken = client.post("/api/signup/tutor", json={**form, "email": "taken@horizon.test"})
    assert new.status_code == taken.status_code == 202
    assert {**new.json(), "email": ""} == {**taken.json(), "email": ""}
    assert (_verify(client, "000000", "ali@horizon.test").json()
            == _verify(client, "000000", "taken@horizon.test").json())
    mail.up()
    _resend(client, "ali@horizon.test")
    code = mail.outbox.latest(to="ali@horizon.test", kind="otp")["meta"]["otp"]
    assert _verify(client, code, "ali@horizon.test").status_code == 200


# ---- the Brevo adapter (mocked HTTP, never the network) behind the same three flows ----------------------------------

def _rejected(request):
    return httpx.Response(401, json={"code": "unauthorized"})


def _timed_out(request):
    raise httpx.ReadTimeout("slow")


def _brevo(handler, api_key="test-key-123", sender="no-reply@tutomax.test"):
    return BrevoEmailBackend(api_key=api_key, sender=sender,
                             client=httpx.Client(transport=httpx.MockTransport(handler)))


@pytest.mark.parametrize("handler,settings", [
    (_rejected, {}), (_timed_out, {}), (_rejected, {"api_key": None}), (_rejected, {"sender": ""}),
    (_rejected, {"api_key": "kéy"})], ids=["rejected", "timeout", "no-key", "no-sender", "unusable-key"])
def test_brevo_failure_is_never_a_500(client, db_session, admin, mail, caplog, handler, settings):
    caplog.set_level(logging.INFO, logger="tutomax.email")
    _tutor(db_session)
    db_session.add(User(academy_id=admin.academy_id, email="done@horizon.test", full_name="Done", role=Role.TUTOR,
                        password_hash="x", email_verified=True))
    db_session.commit()
    set_email_service(EmailService(_brevo(handler, **settings)))
    invite = client.post("/api/invitations",
                         json={"email": "new.tutor@horizon.test", "full_name": "Ayesha Malik", "role": "tutor"})
    assert invite.status_code == 201 and invite.json()["email_sent"] is False
    _resend(client)
    assert client.post("/api/auth/forgot-password", json={"email": "done@horizon.test"}).status_code == 202
    for kind in ("invite", "otp", "password_reset"):
        assert f"email NOT sent kind={kind}" in caplog.text
    assert "test-key-123" not in caplog.text and "done@horizon.test" not in caplog.text


def test_brevo_settings_are_trimmed_and_have_no_default_sender(monkeypatch):
    monkeypatch.setenv("EMAIL_BACKEND", " Brevo ")
    monkeypatch.setenv("BREVO_API_KEY", " test-key-123\n")
    monkeypatch.delenv("BREVO_SENDER", raising=False)
    backend = build_backend()
    assert backend.api_key == "test-key-123" and backend.sender == ""
    with pytest.raises(EmailError, match="BREVO_SENDER"):
        backend.send(templates.otp_email("a@example.com", "123456"))
