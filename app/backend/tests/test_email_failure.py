"""Day 8: a mail outage (EmailError) must not become a 500 at the invite, OTP and reset call sites (Javeria's open note).
The DB row is committed first, the failure is logged by kind only, and the user can ask again."""
import logging

import pytest

from app.core.security import hash_password
from app.email import EmailBackend, EmailError
from app.email.console import ConsoleEmailBackend
from app.email.service import EmailService, set_email_service
from app.invites.deps import academy_admin_required
from app.main import app
from app.models import Academy, Invitation, OtpCode, PasswordResetToken, Role, User

PW = "Secret123"
ACCEPT = {"password": PW, "confirm_password": PW,
          "linkedin_url": "linkedin.com/in/example-ayesha"}


class DownBackend(EmailBackend):
    def send(self, message):
        raise EmailError("provider down SECRET-DETAIL")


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
    assert r.json() == {"email": body["email"], "otp_required": True}
    assert db_session.query(OtpCode).count() == 1  # code exists, only the mail was lost
    assert mail.outbox.latest(to=body["email"], kind="otp") is None
    # resend after the cooldown, outage over
    row = db_session.query(OtpCode).one()
    from datetime import timedelta
    from app.models.base_mixins import utcnow
    row.created_at = utcnow() - timedelta(seconds=61)
    db_session.commit()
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
    assert db_session.query(OtpCode).count() == 1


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
    assert db_session.query(PasswordResetToken).count() == 1
    assert "email NOT sent kind=password_reset" in caplog.text
    # logs carry the kind only: no address, no provider detail beyond the error text we raise
    assert "sara@horizon.test" not in caplog.text


def test_send_safe_returns_flag_and_does_not_swallow_other_errors(tmp_path):
    from app.email import templates
    msg = templates.otp_email("a@example.com", "123456")
    assert EmailService(DownBackend()).send_safe(msg) is False
    assert EmailService(ConsoleEmailBackend(tmp_path)).send_safe(msg) is True

    class Boom(EmailBackend):
        def send(self, message):
            raise RuntimeError("bug")
    with pytest.raises(RuntimeError):
        EmailService(Boom()).send_safe(msg)
