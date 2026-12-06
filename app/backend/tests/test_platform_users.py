"""S2-22: the Platform Admin sees users across academies and a system health view; nobody else does (contract 25)."""
import pytest

from app.models import Academy, Role, UserStatus
from app.models.base_mixins import utcnow
from test_auth_api import login, make_user

USERS, HEALTH = "/api/platform/users", "/api/platform/health"


@pytest.fixture()
def world(db_session):
    db_session.add(Academy(name="Crescent Tutors"))
    db_session.commit()  # make_user puts the next accounts in the first academy; add a second one below
    boss = make_user(db_session, email="boss@tutomax.test", role=Role.PLATFORM_ADMIN)
    make_user(db_session, email="admin@horizon.test", role=Role.ACADEMY_ADMIN)
    tutor = make_user(db_session, email="tutor@horizon.test")
    pend = make_user(db_session, email="new@horizon.test")
    pend.status = UserStatus.PENDING
    gone = make_user(db_session, email="gone@horizon.test", role=Role.STUDENT, active=False)
    other = Academy(name="Second Academy")
    db_session.add(other)
    db_session.commit()
    outsider = make_user(db_session, email="kid@second.test", role=Role.STUDENT)
    outsider.academy_id = other.id
    tutor.last_login_at = utcnow()
    db_session.commit()
    return {"boss": boss, "other": other, "gone": gone}


@pytest.fixture()
def boss(client, world):
    assert login(client, email="boss@tutomax.test").status_code == 200
    return client


def test_users_of_every_academy_with_their_academy(boss, world):
    body = boss.get(USERS).json()
    assert body["total"] == 6 and len(body["users"]) == 6
    by_email = {u["email"]: u for u in body["users"]}
    assert by_email["kid@second.test"]["academy_name"] == "Second Academy"
    assert by_email["tutor@horizon.test"]["academy_name"] == "Crescent Tutors"
    assert by_email["boss@tutomax.test"]["academy_id"] is None and by_email["boss@tutomax.test"]["academy_name"] is None
    assert by_email["tutor@horizon.test"]["last_login_at"] is not None
    text = boss.get(USERS).text
    assert "password" not in text and "argon" not in text.lower() and "token" not in text.lower()


def test_filters_and_search(boss, world):
    emails = lambda **p: sorted(u["email"] for u in boss.get(USERS, params=p).json()["users"])  # noqa: E731
    assert emails(role="student") == ["gone@horizon.test", "kid@second.test"]
    assert emails(academy_id=world["other"].id) == ["kid@second.test"]
    assert emails(status="pending") == ["new@horizon.test"]
    assert emails(status="deactivated") == ["gone@horizon.test"]
    assert "gone@horizon.test" not in emails(status="active") and "new@horizon.test" not in emails(status="active")
    assert emails(q="SECOND") == ["kid@second.test"]
    assert emails(q="%") == [] and emails(q="_") == []  # wildcards are plain text
    assert boss.get(USERS, params={"role": "king"}).status_code == 422
    assert boss.get(USERS, params={"limit": 0}).status_code == 422
    page = boss.get(USERS, params={"limit": 2, "offset": 4}).json()
    assert page["total"] == 6 and len(page["users"]) == 2


@pytest.mark.parametrize("email,role", [("admin@horizon.test", Role.ACADEMY_ADMIN), ("tutor@horizon.test", Role.TUTOR),
                                        ("gone2@horizon.test", Role.STUDENT)])
def test_nobody_but_the_platform_admin_sees_users_or_health(client, world, db_session, email, role):
    if email.startswith("gone2"):
        make_user(db_session, email=email, role=role)
    assert login(client, email=email).status_code == 200
    for path in (USERS, HEALTH):
        r = client.get(path)
        assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden", path


def test_signed_out_is_401(client):
    assert client.get(USERS).status_code == 401 and client.get(HEALTH).status_code == 401


def test_health_reports_checks_counts_and_never_a_secret(boss, world, db_session):
    body = boss.get(HEALTH).json()
    checks = {c["name"]: c for c in body["checks"]}
    assert checks["database"]["ok"] and "sqlite" in checks["database"]["detail"]
    assert checks["secret_key"]["ok"] is False  # the test run uses the public development key
    assert checks["email"]["ok"] is False and checks["payments"]["ok"] is False
    assert body["status"] == "attention"
    c = body["counts"]
    assert c["academies_active"] == 2 and c["academies_suspended"] == 0
    assert c["users"] == 6 and c["users_pending"] == 1 and c["users_deactivated"] == 1 and c["logins_last_24h"] >= 1
    assert body["users_by_role"]["student"] == 2 and body["users_by_role"]["platform_admin"] == 1
    from app.core.config import DEV_SECRET_KEY
    assert DEV_SECRET_KEY not in boss.get(HEALTH).text


def test_health_counts_a_locked_address_and_a_suspended_academy(boss, world, db_session):
    from app.auth import lockout
    for _ in range(5):
        lockout.record_failure(db_session, "victim@horizon.test")
    lockout.record_failure(db_session, "other@horizon.test")
    world["other"].is_active = False
    db_session.commit()
    c = boss.get(HEALTH).json()["counts"]
    assert c["locked_addresses"] == 1 and c["academies_suspended"] == 1


def test_health_with_production_settings_is_ok(client, world, monkeypatch):
    monkeypatch.setenv("TUTOMAX_SECRET_KEY", "x" * 64)
    monkeypatch.setenv("EMAIL_BACKEND", "brevo")
    monkeypatch.setenv("TUTOMAX_PAYMENT_GATEWAY", "paddle")
    assert login(client, email="boss@tutomax.test").status_code == 200  # after the key: sessions are signed with it
    monkeypatch.setenv("TUTOMAX_COOKIE_SECURE", "1")  # after the login: a test client on http drops secure cookies
    names = {c["name"]: c["ok"] for c in client.get(HEALTH).json()["checks"]}
    assert names["secret_key"] and names["secure_cookie"] and names["email"] and names["payments"]
