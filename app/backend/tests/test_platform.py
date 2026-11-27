"""S2-04: setup command, onboard and list academies (FR-8.1, FR-1.8)."""
import json

import pytest

from app.email.console import ConsoleEmailBackend
from app.email.service import EmailService, get_email_service
from app.main import app
from app.models import Academy, Invitation, Role, User, UserStatus
from app.platform.create_admin import create_platform_admin, main
from test_auth_api import PW, login, make_user

BODY = {"name": "Crescent Tutors", "currency": "pkr", "tax_rate": 16.5,
        "admin_email": "  Head@Crescent.Test ", "admin_full_name": "Hina Shah"}


@pytest.fixture()
def outbox(tmp_path, client):
    backend = ConsoleEmailBackend(tmp_path)
    app.dependency_overrides[get_email_service] = lambda: EmailService(backend)
    return tmp_path


def _boss(db, client):
    create_platform_admin(db, "boss@tutomax.test", "Boss", PW)
    assert login(client, "boss@tutomax.test").status_code == 200


def _mails(folder):
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]


def test_swagger_example_body_is_valid(client):
    from app.platform.schemas import AcademyOnboard
    schema = client.get("/openapi.json").json()["components"]["schemas"]["AcademyOnboard"]
    assert AcademyOnboard.model_validate(schema["examples"][0]).currency == "PKR"


def test_create_platform_admin(db_session):
    user = create_platform_admin(db_session, " Boss@Tutomax.Test ", " Boss ", PW)
    assert user.email == "boss@tutomax.test" and user.full_name == "Boss"
    assert user.role == Role.PLATFORM_ADMIN and user.academy_id is None
    assert user.email_verified and user.status == UserStatus.ACTIVE
    assert user.password_hash.startswith("$argon2")


@pytest.mark.parametrize("email,name,password", [
    ("not-an-email", "Boss", PW), ("a@b@c.test", "Boss", PW), ("boss@tutomax.test", "  ", PW),
    ("boss@tutomax.test", "Boss", "short1"), ("boss@tutomax.test", "Boss", "lettersonly")])
def test_create_platform_admin_rejects_bad_input(db_session, email, name, password):
    with pytest.raises(ValueError):
        create_platform_admin(db_session, email, name, password)
    assert db_session.query(User).count() == 0


def test_create_platform_admin_never_changes_an_existing_account(db_session):
    tutor = make_user(db_session)
    before = tutor.password_hash
    with pytest.raises(ValueError, match="already exists"):
        create_platform_admin(db_session, tutor.email.upper(), "Boss", PW)
    db_session.refresh(tutor)
    assert tutor.role == Role.TUTOR and tutor.password_hash == before


def test_command_works_on_an_empty_database_and_hides_the_password(tmp_path, monkeypatch, capsys):
    from sqlalchemy.orm import sessionmaker

    from app.db import session as db_module
    engine = db_module.make_engine(f"sqlite:///{(tmp_path / 'empty.db').as_posix()}")
    monkeypatch.setattr(db_module, "engine", engine)
    monkeypatch.setattr(db_module, "SessionLocal", sessionmaker(bind=engine, expire_on_commit=False))
    monkeypatch.setenv("TUTOMAX_PLATFORM_ADMIN_PASSWORD", PW)
    args = ["--email", "boss@tutomax.test", "--name", "Boss"]
    assert main(args) == 0
    assert main(args) == 1  # second run: refused
    out = capsys.readouterr()
    assert "Platform Admin created" in out.out and "already exists" in out.err
    assert PW not in out.out + out.err
    engine.dispose()


def test_onboard_creates_academy_code_and_admin_invite(client, db_session, outbox):
    _boss(db_session, client)
    r = client.post("/api/platform/academies", json=BODY)
    assert r.status_code == 201, r.text
    body = r.json()
    academy = db_session.query(Academy).one()
    assert body["academy"] == {"id": academy.id, "name": "Crescent Tutors", "currency": "PKR", "tax_rate": 16.5,
                               "join_code": academy.join_code, "is_active": True,
                               "created_at": body["academy"]["created_at"]}
    assert len(academy.join_code) == 8
    assert body["admin_invitation"]["email"] == "head@crescent.test" and body["invitation_email_sent"] is True
    invite = db_session.query(Invitation).one()
    assert invite.role == Role.ACADEMY_ADMIN and invite.academy_id == academy.id
    mail = _mails(outbox)[0]
    assert mail["to"] == "head@crescent.test" and "Academy Admin" in json.dumps(mail)
    assert academy.join_code not in json.dumps(mail)


def test_onboarded_admin_can_accept_verify_and_sign_in(client, db_session, outbox):
    """Acceptance criteria 1 and 2 at API level, starting with no academy at all."""
    _boss(db_session, client)
    client.post("/api/platform/academies", json=BODY)
    client.post("/api/auth/logout")
    token = _mails(outbox)[0]["meta"]["link"].split("token=")[1]
    assert client.get(f"/api/invitations/{token}").json()["role"] == "academy_admin"
    accept = client.post(f"/api/invitations/{token}/accept", json={"password": PW, "confirm_password": PW})
    assert accept.status_code == 201, accept.text
    code = [m for m in _mails(outbox) if m["meta"].get("otp")][-1]["meta"]["otp"]
    r = client.post("/api/otp/verify", json={"email": "head@crescent.test", "code": code})
    assert r.status_code == 200 and r.json()["redirect_to"] == "/admin/dashboard"
    assert r.json()["user"]["academy_name"] == "Crescent Tutors"
    assert client.get("/api/platform/academies").status_code == 403  # an Academy Admin is not a Platform Admin


def test_list_shows_admin_state_and_user_count(client, db_session, outbox):
    make_user(db_session)  # Horizon: one tutor, no admin
    _boss(db_session, client)
    client.post("/api/platform/academies", json=BODY)
    rows = client.get("/api/platform/academies").json()["academies"]
    assert [a["name"] for a in rows] == ["Crescent Tutors", "Horizon Tutoring Academy"]
    assert rows[0]["user_count"] == 0
    assert rows[0]["admin"] == {"full_name": "Hina Shah", "email": "head@crescent.test", "state": "invited"}
    assert rows[1]["user_count"] == 1 and rows[1]["admin"] is None


@pytest.mark.parametrize("role", [Role.ACADEMY_ADMIN, Role.TUTOR, Role.PARENT, Role.STUDENT])
def test_only_the_platform_admin(client, db_session, outbox, role):
    make_user(db_session, email="x@horizon.test", role=role)
    login(client, "x@horizon.test")
    for r in (client.get("/api/platform/academies"), client.post("/api/platform/academies", json=BODY)):
        assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"
    assert db_session.query(Academy).count() == 1 and _mails(outbox) == []


def test_anonymous_gets_401(client):
    assert client.get("/api/platform/academies").status_code == 401
    assert client.post("/api/platform/academies", json=BODY).status_code == 401


def test_duplicate_name_and_email_create_nothing(client, db_session, outbox):
    _boss(db_session, client)
    assert client.post("/api/platform/academies", json=BODY).status_code == 201
    same_name = client.post("/api/platform/academies",
                            json={**BODY, "name": " crescent TUTORS ", "admin_email": "other@crescent.test"})
    assert same_name.status_code == 409 and same_name.json()["error"]["code"] == "academy_exists"
    taken = client.post("/api/platform/academies",
                        json={**BODY, "name": "Second", "admin_email": "BOSS@tutomax.test"})
    assert taken.status_code == 409 and taken.json()["error"]["code"] == "email_exists"
    assert db_session.query(Academy).count() == 1 and db_session.query(Invitation).count() == 1
    assert len(_mails(outbox)) == 1


@pytest.mark.parametrize("field,value", [
    ("name", "   "), ("name", "x" * 201), ("currency", "RUPEE"), ("currency", "P1R"), ("tax_rate", -1),
    ("tax_rate", 100.01), ("tax_rate", 1.234), ("tax_rate", "abc"), ("admin_email", "nope"),
    ("admin_full_name", "")])
def test_onboard_validation(client, db_session, outbox, field, value):
    _boss(db_session, client)
    r = client.post("/api/platform/academies", json={**BODY, field: value})
    assert r.status_code == 422 and field in r.json()["error"]["fields"], r.text
    assert db_session.query(Academy).count() == 0
