"""Day 4 rules in Javeria's area.

1. PO decision 6 (CR-01): a tutor sign-up that never entered the emailed code gets no reset link, and a reset never
   counts as the email check.
2. S2-04 P1 remainder: an Academy Admin cannot invite an address that has an open Academy Admin invitation."""
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.email.base import EmailBackend
from app.email.service import EmailService, set_email_service
from app.invites.security import hash_token, new_token
from app.models import Academy, Invitation, PasswordResetToken, Role, User, UserStatus
from app.models.base_mixins import utcnow
from app.signup.service import reset_notice_limits
from test_auth_api import PW, login, make_user

FORGOT = "/api/auth/forgot-password"
RESET = "/api/auth/reset-password"
NEW_PW = "Another-horse7"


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
    reset_notice_limits()
    yield backend
    set_email_service(None)
    reset_notice_limits()


def tutor(db, email, verified, status=UserStatus.PENDING):
    user = make_user(db, email=email, role=Role.TUTOR, verified=verified)
    user.status = status
    db.commit()
    return user


def give_token(db, user):
    token = new_token()
    db.add(PasswordResetToken(user_id=user.id, token_hash=hash_token(token), expires_at=utcnow() + timedelta(hours=1)))
    db.commit()
    return token


# --- decision 6 ---

def test_unfinished_signup_gets_the_notice_and_no_link(client, db_session, mail):
    user = tutor(db_session, "new@example.test", verified=False)
    r = client.post(FORGOT, json={"email": "NEW@example.test"})
    assert r.status_code == 202 and r.json() == {"message": "Reset link emailed"}  # the same reply as for everyone
    assert db_session.scalars(select(PasswordResetToken).where(PasswordResetToken.user_id == user.id)).all() == []
    [msg] = mail.sent
    assert msg.to == "new@example.test" and msg.kind == "signup_unfinished"
    assert "never finished" in msg.body_text and "/signup" in msg.body_text and "reset?token" not in msg.body_text
    assert "Academy" not in msg.body_text and "Sana" not in msg.body_text  # no academy name, no stored detail
    assert user.email_verified is False


def test_unfinished_notice_is_limited_per_address(client, db_session, mail):
    tutor(db_session, "new@example.test", verified=False)
    for _ in range(8):
        assert client.post(FORGOT, json={"email": "new@example.test"}).status_code == 202
    assert len(mail.sent) == 5  # the same hourly cap as the sign-up notice


def test_verified_pending_tutor_and_everyone_else_still_get_a_link(client, db_session, mail):
    tutor(db_session, "waiting@example.test", verified=True)  # code entered, waiting for approval
    make_user(db_session, email="student@example.test", role=Role.STUDENT, verified=False)  # not a sign-up
    for email in ("waiting@example.test", "student@example.test"):
        client.post(FORGOT, json={"email": email})
    assert [m.kind for m in mail.sent] == ["password_reset", "password_reset"]


def test_an_old_link_of_an_unfinished_signup_cannot_reset_or_verify(client, db_session, mail):
    user = tutor(db_session, "new@example.test", verified=False)
    token = give_token(db_session, user)  # issued before decision 6
    old_hash = user.password_hash
    r = client.post(RESET, json={"token": token, "password": NEW_PW, "confirm_password": NEW_PW})
    assert r.status_code == 410, r.text
    db_session.refresh(user)
    assert user.email_verified is False and user.password_hash == old_hash and user.password_changed_at is None


def test_a_normal_reset_still_works_and_does_not_touch_verification(client, db_session, mail):
    user = tutor(db_session, "waiting@example.test", verified=True)
    token = give_token(db_session, user)
    assert client.post(RESET, json={"token": token, "password": NEW_PW, "confirm_password": NEW_PW}).status_code == 200


def test_signing_up_again_after_the_notice_still_works(client, db_session, mail):
    academy = Academy(name="Join Academy")
    db_session.add(academy)
    db_session.commit()
    code = academy.join_code
    tutor(db_session, "new@example.test", verified=False).academy_id = academy.id
    db_session.commit()
    client.post(FORGOT, json={"email": "new@example.test"})
    r = client.post("/api/signup/tutor", json={
        "full_name": "New Tutor", "email": "new@example.test", "password": PW, "confirm_password": PW,
        "linkedin_url": "https://www.linkedin.com/in/example-new-tutor", "academy_code": code})
    assert r.status_code == 202, r.text
    assert [m.kind for m in mail.sent] == ["signup_unfinished", "otp"]


# --- second open Academy Admin invitation ---

@pytest.fixture()
def admin(client, db_session, mail):
    academy = Academy(name="Mine Academy")
    db_session.add(academy)
    db_session.commit()
    boss = make_user(db_session, email="admin@mine.test", role=Role.ACADEMY_ADMIN)
    boss.academy_id = academy.id
    db_session.commit()
    other = Academy(name="Other Academy")
    db_session.add(other)
    db_session.commit()
    assert login(client, "admin@mine.test").status_code == 200
    return {"academy": academy, "other": other, "boss": boss}


def open_admin_link(db, academy, email="hina@example.test", used=False, days=7):
    inv = Invitation(academy_id=academy.id, invited_by_id=1, email=email, full_name="Hina Shah",
                     role=Role.ACADEMY_ADMIN, token_hash=hash_token(new_token()),
                     expires_at=utcnow() + timedelta(days=days), used_at=utcnow() if used else None)
    db.add(inv)
    db.commit()
    return inv


def invite(client, email="hina@example.test", role="tutor"):
    return client.post("/api/invitations", json={"email": email, "full_name": "Hina Shah", "role": role})


@pytest.mark.parametrize("role", ["tutor", "student", "parent"])
def test_open_admin_invitation_elsewhere_blocks_a_new_invite(client, db_session, mail, admin, role):
    link = open_admin_link(db_session, admin["other"])
    r = invite(client, "HINA@example.test", role)
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_exists"
    assert "academy" not in r.json()["error"]["message"].lower()  # says nothing about the other academy
    db_session.refresh(link)
    assert link.used_at is None
    assert db_session.scalars(select(Invitation).where(Invitation.academy_id == admin["academy"].id)).all() == []
    assert mail.sent == []


def test_used_or_expired_admin_invitations_do_not_block(client, db_session, mail, admin):
    open_admin_link(db_session, admin["other"], used=True)
    open_admin_link(db_session, admin["other"], days=-1)
    assert invite(client).status_code == 201


def test_an_open_tutor_invitation_elsewhere_does_not_block(client, db_session, mail, admin):
    other_admin = make_user(db_session, email="o@other.test", role=Role.ACADEMY_ADMIN)
    db_session.add(Invitation(academy_id=admin["other"].id, invited_by_id=other_admin.id, email="hina@example.test",
                              full_name="Hina Shah", role=Role.TUTOR, token_hash=hash_token(new_token()),
                              expires_at=utcnow() + timedelta(days=7)))
    db_session.commit()
    assert invite(client).status_code == 201
