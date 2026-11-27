"""S1-16 hardening tests for invite accept: concurrency (stale reads) and the unique-email race."""
import pytest

from app.email.console import ConsoleEmailBackend
from app.email.service import EmailService, set_email_service
from app.invites import service as invite_service
from app.invites.deps import academy_admin_required
from app.main import app
from app.models import Academy, Invitation, Role, User

OK = {"password": "Secret123", "confirm_password": "Secret123",
      "linkedin_url": "linkedin.com/in/example-ayesha"}


@pytest.fixture()
def outbox(tmp_path):
    backend = ConsoleEmailBackend(tmp_path / "outbox")
    set_email_service(EmailService(backend))
    yield backend
    set_email_service(None)


@pytest.fixture()
def invited(client, db_session, outbox):
    a = Academy(name="Race Academy")
    db_session.add(a)
    db_session.flush()
    admin = User(academy_id=a.id, email="boss@race.test", full_name="Boss", role=Role.ACADEMY_ADMIN,
                 password_hash="x", email_verified=True)
    db_session.add(admin)
    db_session.commit()
    app.dependency_overrides[academy_admin_required] = lambda: admin
    try:
        r = client.post("/api/invitations", json={"email": "t@race.test", "full_name": "T", "role": "tutor"})
        assert r.status_code == 201
    finally:
        app.dependency_overrides.pop(academy_admin_required, None)
    return outbox.latest(to="t@race.test", kind="invite")["meta"]["link"].split("token=")[1]


def test_second_accept_with_a_stale_read_gets_410_not_500(client, db_session, invited, monkeypatch):
    """Both requests passed find_open_invitation before either committed: the loser must not create a second user."""
    stale = db_session.query(Invitation).one()
    real = invite_service.find_open_invitation
    assert client.post(f"/api/invitations/{invited}/accept", json=OK).status_code == 201
    monkeypatch.setattr(invite_service, "find_open_invitation", lambda db, token: stale)
    r = client.post(f"/api/invitations/{invited}/accept", json=OK)
    monkeypatch.setattr(invite_service, "find_open_invitation", real)
    assert r.status_code == 410 and r.json()["error"]["code"] == "invalid_link"
    assert db_session.query(User).filter_by(email="t@race.test").count() == 1


def test_unique_email_race_is_410_not_500(client, db_session, invited, monkeypatch):
    """The claim succeeds but the email was created by someone else in between: IntegrityError becomes 410."""
    db_session.add(User(academy_id=db_session.query(Academy).one().id, email="t@race.test", full_name="Other",
                        role=Role.TUTOR, password_hash="x", email_verified=False))
    db_session.commit()
    r = client.post(f"/api/invitations/{invited}/accept", json=OK)
    assert r.status_code == 410 and r.json()["error"]["code"] == "invalid_link"
    assert db_session.query(User).filter_by(email="t@race.test").count() == 1
    db_session.expire_all()
    assert db_session.query(Invitation).one().used_at is not None  # link is burned


def test_weak_password_still_does_not_burn_the_link(client, db_session, invited):
    r = client.post(f"/api/invitations/{invited}/accept", json={"password": "short1", "confirm_password": "short1"})
    assert r.status_code == 422
    assert client.post(f"/api/invitations/{invited}/accept", json=OK).status_code == 201
