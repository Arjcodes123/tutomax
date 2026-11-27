import time
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import Depends

from app.core.security import create_session_token, hash_password, verify_password
from app.deps import get_current_user, require_roles
from app.main import app
from app.models import Academy, Role, SessionSetting, User

PW = "Correct-horse9"


def make_user(db, email="tutor@horizon.test", role=Role.TUTOR, verified=True, active=True, pw=PW):
    academy = None
    if role is not Role.PLATFORM_ADMIN:
        academy = db.query(Academy).first()
        if academy is None:
            academy = Academy(name="Horizon Tutoring Academy")
            db.add(academy)
            db.flush()
    u = User(academy_id=academy.id if academy else None, email=email, full_name="Sana Khan", role=role,
             password_hash=hash_password(pw) if pw else None, email_verified=verified, is_active=active)
    db.add(u)
    db.commit()
    return u


def login(client, email="tutor@horizon.test", password=PW):
    return client.post("/api/auth/login", json={"email": email, "password": password})


# Probe routes for the RBAC dependencies (registered once, test-only).
if not any(getattr(r, "path", "") == "/api/_probe/tutor" for r in app.routes):
    @app.get("/api/_probe/tutor")
    def _tutor_only(user: User = Depends(require_roles(Role.TUTOR))):
        return {"id": user.id}

    @app.get("/api/_probe/any")
    def _any(user: User = Depends(get_current_user)):
        return {"id": user.id}


def test_password_hash_is_argon2():
    h = hash_password(PW)
    assert h.startswith("$argon2id$") and PW not in h
    assert verify_password(PW, h) and not verify_password("wrong", h)
    assert not verify_password(PW, None) and not verify_password(PW, "garbage")


def test_login_success_sets_httponly_cookie(client, db_session):
    make_user(db_session)
    r = login(client, email="  Tutor@Horizon.TEST ")
    assert r.status_code == 200
    body = r.json()
    assert body["redirect_to"] == "/teacher/dashboard"
    assert body["user"] == {"id": 1, "email": "tutor@horizon.test", "full_name": "Sana Khan", "role": "tutor",
                            "status": "active", "academy_id": 1, "academy_name": "Horizon Tutoring Academy", "email_verified": True}
    assert "password" not in r.text
    cookie = r.headers["set-cookie"].lower()
    assert "tutomax_session=" in cookie and "httponly" in cookie and "samesite=lax" in cookie
    assert db_session.get(User, 1).last_login_at is not None


@pytest.mark.parametrize("role,target", [(Role.ACADEMY_ADMIN, "/admin/dashboard"), (Role.PARENT, "/home"),
                                         (Role.STUDENT, "/home"), (Role.PLATFORM_ADMIN, "/platform")])
def test_redirect_by_role(client, db_session, role, target):
    make_user(db_session, email="x@y.test", role=role)
    assert login(client, "x@y.test").json()["redirect_to"] == target


def test_wrong_password_and_unknown_email_are_identical(client, db_session):
    make_user(db_session)
    a = login(client, password="nope-nope1")
    b = login(client, email="ghost@horizon.test")
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json() == {"error": {"code": "invalid_credentials",
                                              "message": "Incorrect email or password. Please try again."}}
    assert "set-cookie" not in a.headers


def test_user_without_password_cannot_login(client, db_session):
    make_user(db_session, pw=None)
    assert login(client).json()["error"]["code"] == "invalid_credentials"


def test_unverified_email_gets_403_and_no_cookie(client, db_session):
    make_user(db_session, verified=False)
    r = login(client)
    assert r.status_code == 403 and r.json()["error"]["code"] == "email_not_verified"
    assert "set-cookie" not in r.headers


def test_disabled_account(client, db_session):
    make_user(db_session, active=False)
    r = login(client)
    assert r.status_code == 403 and r.json()["error"]["code"] == "account_disabled"


def test_login_validation_error_format(client):
    r = client.post("/api/auth/login", json={"email": "not-an-email", "password": ""})
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "validation_error" and set(err["fields"]) == {"email", "password"}
    assert err["fields"]["email"] == "Enter a valid email address."


def test_rate_limit_after_five_failures(client, db_session):
    make_user(db_session)
    for _ in range(5):
        assert login(client, password="bad-pass1").status_code == 401
    r = login(client)  # even the right password is blocked while locked
    assert r.status_code == 429
    assert r.json()["error"]["code"] == "rate_limited" and r.json()["error"]["retry_after_seconds"] > 0
    assert "retry-after" in r.headers


def test_failure_tracker_forgets_old_entries(monkeypatch):
    import importlib
    auth_router = importlib.import_module("app.auth.router")
    auth_router.reset_rate_limits()
    old = time.time() - auth_router.LOCK_SECONDS - 5
    for i in range(20):
        auth_router._failures[f"ghost{i}@x.test"] = [old]
    monkeypatch.setattr(auth_router, "MAX_TRACKED_EMAILS", 10)
    assert auth_router._recent_failures("ghost0@x.test") == []
    assert len(auth_router._failures) == 0  # expired entries purged, empty list not stored


def test_success_clears_failure_count(client, db_session):
    make_user(db_session)
    for _ in range(4):
        login(client, password="bad-pass1")
    assert login(client).status_code == 200
    for _ in range(4):
        assert login(client, password="bad-pass1").status_code == 401


def test_me_requires_cookie(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401 and r.json()["error"]["code"] == "not_authenticated"


def test_me_returns_user_directly(client, db_session):
    make_user(db_session)
    login(client)
    r = client.get("/api/auth/me")
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "tutor@horizon.test" and body["role"] == "tutor"
    assert body["idle_timeout_minutes"] == 30 and "user" not in body


def test_logout_clears_cookie(client, db_session):
    make_user(db_session)
    login(client)
    r = client.post("/api/auth/logout")
    assert r.status_code == 204 and r.content == b""
    assert "tutomax_session=" in r.headers["set-cookie"] and "max-age=0" in r.headers["set-cookie"].lower()
    assert client.get("/api/auth/me").json()["error"]["code"] == "not_authenticated"


def test_logout_without_session_still_204(client):
    assert client.post("/api/auth/logout").status_code == 204


def test_tampered_token_rejected(client, db_session):
    make_user(db_session)
    client.cookies.set("tutomax_session", "abc.def.ghi")
    assert client.get("/api/auth/me").json()["error"]["code"] == "not_authenticated"


def _set_token(client, user_id, idle_minutes, login_hours_ago=0):
    now = datetime.now(timezone.utc)
    last = now - timedelta(minutes=idle_minutes)
    issued = now - timedelta(hours=login_hours_ago) if login_hours_ago else last
    client.cookies.set("tutomax_session", create_session_token(user_id, now=last, issued_at=issued))


def test_idle_session_expires(client, db_session):
    u = make_user(db_session)
    _set_token(client, u.id, idle_minutes=31)
    r = client.get("/api/auth/me")
    assert r.status_code == 401 and r.json()["error"]["code"] == "session_expired"


def test_active_session_slides(client, db_session):
    u = make_user(db_session)
    _set_token(client, u.id, idle_minutes=29)
    r = client.get("/api/auth/me")
    assert r.status_code == 200 and "tutomax_session=" in r.headers["set-cookie"]  # cookie refreshed
    assert client.get("/api/auth/me").status_code == 200


def test_absolute_session_limit(client, db_session):
    u = make_user(db_session)
    _set_token(client, u.id, idle_minutes=1, login_hours_ago=13)
    assert client.get("/api/auth/me").json()["error"]["code"] == "session_expired"


def test_academy_timeout_override(client, db_session):
    u = make_user(db_session)
    db_session.add(SessionSetting(academy_id=u.academy_id, idle_timeout_minutes=5))
    db_session.commit()
    _set_token(client, u.id, idle_minutes=6)
    assert client.get("/api/auth/me").json()["error"]["code"] == "session_expired"
    _set_token(client, u.id, idle_minutes=4)
    assert client.get("/api/auth/me").json()["idle_timeout_minutes"] == 5


def test_deactivated_user_loses_session(client, db_session):
    u = make_user(db_session)
    login(client)
    u.is_active = False
    db_session.commit()
    r = client.get("/api/auth/me")
    assert r.status_code == 403 and r.json()["error"]["code"] == "account_disabled"


def test_require_roles(client, db_session):
    make_user(db_session)
    assert client.get("/api/_probe/tutor").status_code == 401
    login(client)
    assert client.get("/api/_probe/tutor").status_code == 200
    client.post("/api/auth/logout")
    make_user(db_session, email="admin@horizon.test", role=Role.ACADEMY_ADMIN)
    login(client, "admin@horizon.test")
    r = client.get("/api/_probe/tutor")
    assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"
    assert client.get("/api/_probe/any").status_code == 200


def test_unknown_route_uses_error_format(client):
    r = client.get("/api/nope")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"


def test_password_rule_has_an_upper_limit():
    from app.core.security import MAX_PASSWORD_LENGTH, password_problem
    assert password_problem("A1" * (MAX_PASSWORD_LENGTH // 2)) is None
    assert password_problem("A1" * (MAX_PASSWORD_LENGTH // 2) + "b") == f"Must be at most {MAX_PASSWORD_LENGTH} characters."
    assert password_problem("short1") == "Must be at least 8 characters."
