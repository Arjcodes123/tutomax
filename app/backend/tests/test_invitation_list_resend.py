"""S2-08, my part: list the pending invitations and resend one (contract 12.2, FR-1.3)."""
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.email.base import EmailBackend, EmailError
from app.email.service import EmailService, set_email_service
from app.invites.security import hash_token, new_token
from app.models import Academy, Invitation, Role
from app.models.base_mixins import utcnow
from test_auth_api import PW, login, make_user

URL = "/api/invitations"


class Mail(EmailBackend):
    def __init__(self):
        self.sent, self.fail = [], False

    def send(self, message):
        if self.fail:
            raise EmailError("down")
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
        out[f"{key}_admin"] = boss
    db_session.commit()
    assert login(client, "admin@mine.test").status_code == 200
    return out


def add_invitation(db, academy, admin, email, role=Role.TUTOR, used=False, days=7, name="Ayesha Malik"):
    inv = Invitation(academy_id=academy.id, invited_by_id=admin.id, email=email, full_name=name, role=role,
                     token_hash=hash_token(new_token()), expires_at=utcnow() + timedelta(days=days),
                     used_at=utcnow() if used else None)
    db.add(inv)
    db.commit()
    return inv


def test_list_shows_open_and_expired_unused_invitations_of_this_academy_only(client, db_session, w):
    open_one = add_invitation(db_session, w["mine"], w["mine_admin"], "a@example.test")
    expired = add_invitation(db_session, w["mine"], w["mine_admin"], "b@example.test", Role.STUDENT, days=-1)
    add_invitation(db_session, w["mine"], w["mine_admin"], "used@example.test", used=True)
    add_invitation(db_session, w["mine"], w["mine_admin"], "head@example.test", Role.ACADEMY_ADMIN)  # the platform's
    add_invitation(db_session, w["other"], w["other_admin"], "c@example.test")
    r = client.get(URL)
    assert r.status_code == 200
    rows = r.json()["invitations"]
    assert [row["id"] for row in rows] == [expired.id, open_one.id]  # newest first
    assert rows[0]["state"] == "expired" and rows[1]["state"] == "open"
    assert set(rows[1]) == {"id", "email", "full_name", "role", "created_at", "expires_at", "state", "class_id",
                            "class_name", "child_user_id", "child_name"}
    assert rows[1]["role"] == "tutor" and rows[1]["full_name"] == "Ayesha Malik"
    assert "token" not in str(rows).lower()


def test_new_academy_has_an_empty_list(client, w):
    assert client.get(URL).json() == {"invitations": []}


def test_a_replaced_or_accepted_invitation_leaves_the_list(client, w):
    assert client.post(URL, json={"email": "x@example.test", "full_name": "X Person", "role": "student"}).status_code == 201
    assert client.post(URL, json={"email": "x@example.test", "full_name": "X Person", "role": "student"}).status_code == 201
    assert [row["email"] for row in client.get(URL).json()["invitations"]] == ["x@example.test"]


def test_resend_sends_a_new_link_and_the_old_one_dies(client, db_session, w, mail):
    old = add_invitation(db_session, w["mine"], w["mine_admin"], "a@example.test", Role.STUDENT, name="Zain Malik")
    old_hash = old.token_hash
    r = client.post(f"{URL}/{old.id}/resend")
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["id"] != old.id and body["email"] == "a@example.test" and body["role"] == "student"
    assert body["email_sent"] is True and set(body) == {"id", "email", "role", "expires_at", "email_sent"}
    [msg] = mail.sent
    assert msg.to == "a@example.test" and msg.kind == "invite" and "Zain Malik" in msg.body_text
    new_token_ = msg.meta["link"].split("token=")[1]
    db_session.refresh(old)
    assert old.used_at is not None and old.token_hash == old_hash
    assert client.get(f"{URL}/{new_token_}").json()["full_name"] == "Zain Malik"
    assert [row["id"] for row in client.get(URL).json()["invitations"]] == [body["id"]]


def test_resend_of_an_expired_invitation_works(client, db_session, w):
    old = add_invitation(db_session, w["mine"], w["mine_admin"], "a@example.test", days=-2)
    r = client.post(f"{URL}/{old.id}/resend")
    assert r.status_code == 201
    assert [row["state"] for row in client.get(URL).json()["invitations"]] == ["open"]


def test_failed_resend_email_keeps_the_older_link_and_says_so(client, db_session, w, mail):
    old = add_invitation(db_session, w["mine"], w["mine_admin"], "a@example.test")
    mail.fail = True
    r = client.post(f"{URL}/{old.id}/resend")
    assert r.status_code == 201 and r.json()["email_sent"] is False
    db_session.refresh(old)
    assert old.used_at is None
    assert len(client.get(URL).json()["invitations"]) == 1  # one row per address


def test_resend_errors(client, db_session, w, mail):
    used = add_invitation(db_session, w["mine"], w["mine_admin"], "u@example.test", used=True)
    foreign = add_invitation(db_session, w["other"], w["other_admin"], "f@example.test")
    admin_link = add_invitation(db_session, w["mine"], w["mine_admin"], "h@example.test", Role.ACADEMY_ADMIN)
    r = client.post(f"{URL}/{used.id}/resend")
    assert r.status_code == 409 and r.json()["error"]["code"] == "invitation_used"
    for target in (foreign.id, admin_link.id, 99999):
        r = client.post(f"{URL}/{target}/resend")
        assert r.status_code == 404 and r.json()["error"]["code"] == "not_found", target
    assert client.post(f"{URL}/0/resend").status_code == 422
    assert client.post(f"{URL}/99999999999/resend").status_code == 422
    assert mail.sent == []
    assert db_session.scalars(select(Invitation).where(Invitation.email == "f@example.test")).all() == [foreign]


def test_resend_after_the_person_registered_is_the_generic_409(client, db_session, w, mail):
    old = add_invitation(db_session, w["mine"], w["mine_admin"], "taken@example.test")
    make_user(db_session, email="taken@example.test", role=Role.STUDENT)
    r = client.post(f"{URL}/{old.id}/resend")
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_exists" and mail.sent == []


def test_resend_is_blocked_by_an_open_admin_link_of_that_address(client, db_session, w, mail):
    old = add_invitation(db_session, w["mine"], w["mine_admin"], "a@example.test")
    add_invitation(db_session, w["other"], w["other_admin"], "a@example.test", Role.ACADEMY_ADMIN)
    r = client.post(f"{URL}/{old.id}/resend")
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_exists" and mail.sent == []


@pytest.mark.parametrize("role", [Role.TUTOR, Role.PARENT, Role.STUDENT])
def test_only_the_academy_admin_may_list_or_resend(client, db_session, w, role):
    inv = add_invitation(db_session, w["mine"], w["mine_admin"], "a@example.test")
    client.cookies.clear()
    assert client.get(URL).status_code == 401 and client.post(f"{URL}/{inv.id}/resend").status_code == 401
    user = make_user(db_session, email="x@example.test", role=role)
    user.academy_id = w["mine"].id
    db_session.commit()
    assert login(client, "x@example.test").status_code == 200
    assert client.get(URL).status_code == 403 and client.post(f"{URL}/{inv.id}/resend").status_code == 403
