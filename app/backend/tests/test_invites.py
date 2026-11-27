"""S1-05 invitation tests. Most tests override the admin dependency with a real admin row (a User, like
require_roles returns); test_create_with_real_rbac_cookie goes through Abdul Rehman Javaid's real cookie auth."""
from datetime import timedelta

import pytest

from app.email.console import ConsoleEmailBackend
from app.email.service import EmailService, set_email_service
from app.invites.deps import academy_admin_required
from app.invites.security import verify_password
from app.main import app
from app.models import Academy, Invitation, Role, User
from app.models.base_mixins import utcnow


@pytest.fixture()
def outbox(tmp_path):
    backend = ConsoleEmailBackend(tmp_path / "outbox")
    set_email_service(EmailService(backend))
    yield backend
    set_email_service(None)


@pytest.fixture()
def world(db_session):
    a = Academy(name="Horizon Tutoring Academy")
    b = Academy(name="Other Academy")
    db_session.add_all([a, b])
    db_session.flush()
    admin = User(academy_id=a.id, email="admin@horizon.test", full_name="Sana Khan", role=Role.ACADEMY_ADMIN,
                 password_hash="x", email_verified=True)
    db_session.add(admin)
    db_session.commit()
    return {"academy": a, "other": b, "admin": admin}


@pytest.fixture()
def as_admin(world):
    app.dependency_overrides[academy_admin_required] = lambda: world["admin"]
    yield world["admin"]
    app.dependency_overrides.pop(academy_admin_required, None)


def _invite(client, email="New.Tutor@Horizon.test", role="tutor"):
    return client.post("/api/invitations", json={"email": email, "full_name": "Ayesha Malik", "role": role})


def _token(outbox, to="new.tutor@horizon.test"):
    link = outbox.latest(to=to, kind="invite")["meta"]["link"]
    return link.split("token=")[1]


def test_create_requires_login(client, outbox):
    r = _invite(client)
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "not_authenticated"


def test_create_invitation_sends_email_and_stores_hash(client, db_session, world, as_admin, outbox):
    r = _invite(client)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["email"] == "new.tutor@horizon.test" and body["role"] == "tutor"
    assert body["expires_at"].endswith("Z")
    token = _token(outbox)
    inv = db_session.get(Invitation, body["id"])
    assert inv.academy_id == world["academy"].id and inv.invited_by_id == as_admin.id
    assert token not in inv.token_hash and len(inv.token_hash) == 64


def test_cannot_invite_admin_role(client, as_admin, outbox):
    r = _invite(client, role="academy_admin")
    assert r.status_code == 422
    assert "role" in r.json()["error"]["fields"]


def test_bad_email_is_422_in_contract_format(client, as_admin, outbox):
    r = _invite(client, email="not-an-email")
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "validation_error" and "email" in err["fields"]


def test_existing_user_email_conflicts(client, as_admin, outbox):
    r = _invite(client, email="admin@horizon.test")
    assert r.status_code == 409 and r.json()["error"]["code"] == "email_exists"
    assert r.json()["error"]["message"] == "This email cannot be invited. Check the address or contact support."  # PO decision, Day 5


def test_get_invitation_details(client, as_admin, outbox):
    _invite(client)
    r = client.get(f"/api/invitations/{_token(outbox)}")
    assert r.status_code == 200
    assert r.json() == {"full_name": "Ayesha Malik", "email": "new.tutor@horizon.test", "role": "tutor",
                        "academy_name": "Horizon Tutoring Academy", "invited_by_name": "Sana Khan"}


def test_unknown_token_is_410(client, outbox):
    r = client.get("/api/invitations/nonsense")
    assert r.status_code == 410 and r.json()["error"]["code"] == "invalid_link"


def test_accept_creates_unverified_user_and_sends_otp(client, db_session, as_admin, outbox):
    _invite(client)
    token = _token(outbox)
    r = client.post(f"/api/invitations/{token}/accept", json={"password": "Secret123", "confirm_password": "Secret123",
                          "linkedin_url": "linkedin.com/in/example-ayesha"})
    assert r.status_code == 201, r.text
    assert r.json() == {"email": "new.tutor@horizon.test", "otp_required": True, "email_sent": True}
    assert "set-cookie" not in r.headers
    user = db_session.query(User).filter_by(email="new.tutor@horizon.test").one()
    assert user.role is Role.TUTOR and user.academy_id == as_admin.academy_id
    assert user.email_verified is False
    assert user.password_hash.startswith("$argon2") and verify_password("Secret123", user.password_hash)
    assert outbox.latest(to="new.tutor@horizon.test", kind="otp") is not None


def test_invite_is_single_use(client, as_admin, outbox):
    _invite(client)
    token = _token(outbox)
    ok = {"password": "Secret123", "confirm_password": "Secret123",
          "linkedin_url": "linkedin.com/in/example-ayesha"}
    assert client.post(f"/api/invitations/{token}/accept", json=ok).status_code == 201
    again = client.post(f"/api/invitations/{token}/accept", json=ok)
    assert again.status_code == 410 and again.json()["error"]["code"] == "invalid_link"
    assert client.get(f"/api/invitations/{token}").status_code == 410


def test_expired_invite_is_410(client, db_session, as_admin, outbox):
    r = _invite(client).json()
    inv = db_session.get(Invitation, r["id"])
    inv.expires_at = utcnow() - timedelta(minutes=1)
    db_session.commit()
    assert client.get(f"/api/invitations/{_token(outbox)}").status_code == 410


@pytest.mark.parametrize("pw,confirm,field", [
    ("short1", "short1", "password"),
    ("allletters", "allletters", "password"),
    ("Secret123", "Secret124", "confirm_password"),
])
def test_accept_validation(client, db_session, as_admin, outbox, pw, confirm, field):
    _invite(client)
    token = _token(outbox)
    r = client.post(f"/api/invitations/{token}/accept", json={"password": pw, "confirm_password": confirm,
                          "linkedin_url": "linkedin.com/in/example-ayesha"})
    assert r.status_code == 422 and field in r.json()["error"]["fields"]
    # a failed attempt must not burn the invite
    assert client.get(f"/api/invitations/{token}").status_code == 200
    assert db_session.query(User).filter_by(email="new.tutor@horizon.test").count() == 0


def test_reinvite_replaces_old_link(client, as_admin, outbox):
    _invite(client)
    first = _token(outbox)
    _invite(client)
    second = _token(outbox)
    assert first != second
    assert client.get(f"/api/invitations/{first}").status_code == 410
    assert client.get(f"/api/invitations/{second}").status_code == 200


def test_non_admin_cannot_invite_with_real_rbac(client, db_session, world, outbox):
    from app.core.security import create_session_token, hash_password
    tutor = User(academy_id=world["academy"].id, email="t@horizon.test", full_name="T", role=Role.TUTOR,
                 password_hash=hash_password("Secret123"), email_verified=True)
    db_session.add(tutor)
    db_session.commit()
    client.cookies.set("tutomax_session", create_session_token(tutor.id))
    r = _invite(client)
    assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"


def test_create_with_real_rbac_cookie(client, db_session, world, outbox):
    from app.core.security import create_session_token
    client.cookies.set("tutomax_session", create_session_token(world["admin"].id))
    assert _invite(client).status_code == 201
