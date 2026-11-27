"""CR-01: model fields (join code, user status) and what a pending tutor may see (rules 3, 6, 10, 15)."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.join_code import JOIN_CODE_ALPHABET, generate_join_code
from app.models import Academy, Role, SessionSetting, User, UserStatus
from app.models import academy as academy_module
from app.models.academy import find_academy_by_join_code, unused_join_code
from app.seed import seed
from test_auth_api import login, make_user


def _pending(db):
    user = make_user(db, email="new.tutor@horizon.test")
    user.status = UserStatus.PENDING
    db.commit()
    return user


def test_join_code_alphabet_and_length():
    assert len(JOIN_CODE_ALPHABET) == len(set(JOIN_CODE_ALPHABET)) == 31
    assert not set("0O1IL") & set(JOIN_CODE_ALPHABET)
    for _ in range(200):
        code = generate_join_code()
        assert len(code) == 8 and set(code) <= set(JOIN_CODE_ALPHABET)


def test_every_new_academy_gets_its_own_code(db_session):
    db_session.add_all([Academy(name="A"), Academy(name="B")])
    db_session.commit()
    codes = [a.join_code for a in db_session.query(Academy)]
    assert len(set(codes)) == 2 and all(len(c) == 8 for c in codes)


def test_seed_academies_have_codes(db_session):
    seed(db_session, password="Test-pass-1")
    codes = [a.join_code for a in db_session.query(Academy)]
    assert len(codes) == len(set(codes)) == 2 and all(set(c) <= set(JOIN_CODE_ALPHABET) for c in codes)


def test_code_collision_is_retried(db_session, monkeypatch):
    db_session.add(Academy(name="A", join_code="AAAAAAAA"))
    db_session.commit()
    draws = iter(["AAAAAAAA", "BBBBBBBB", "AAAAAAAA", "CCCCCCCC"])
    monkeypatch.setattr(academy_module, "generate_join_code", lambda: next(draws))
    b = Academy(name="B")
    db_session.add(b)
    db_session.commit()
    assert b.join_code == "BBBBBBBB"
    assert unused_join_code(db_session) == "CCCCCCCC"


def test_duplicate_code_is_refused_by_the_database(db_session):
    db_session.add(Academy(name="A", join_code="AAAAAAAA"))
    db_session.commit()
    db_session.add(Academy(name="B", join_code="AAAAAAAA"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_find_academy_by_code_ignores_case_and_spaces_and_suspended(db_session):
    a = Academy(name="A", join_code="ABCD2345")
    db_session.add(a)
    db_session.commit()
    assert find_academy_by_join_code(db_session, "  abcd2345 ").id == a.id
    for bad in ("ABCD2346", "", "ABCD", "ABCD23456"):
        assert find_academy_by_join_code(db_session, bad) is None
    a.is_active = False
    db_session.commit()
    assert find_academy_by_join_code(db_session, "ABCD2345") is None


def test_status_defaults_to_active_and_linkedin_is_optional(db_session):
    user = make_user(db_session)
    assert user.status == UserStatus.ACTIVE and not user.is_pending and user.linkedin_url is None
    # the database default covers rows written without the ORM default (rule 15)
    db_session.execute(text("INSERT INTO users (academy_id, email, full_name, role, is_active, email_verified, "
                            "created_at) VALUES (1, 'raw@horizon.test', 'Raw', 'tutor', 1, 1, '2026-11-26')"))
    assert db_session.execute(text("SELECT status FROM users WHERE email = 'raw@horizon.test'")).scalar() == "active"


def test_unknown_status_is_refused_by_the_database(db_session):
    make_user(db_session)
    with pytest.raises(IntegrityError):
        db_session.execute(text("UPDATE users SET status = 'approved'"))
    db_session.rollback()


def test_pending_login_and_me_show_no_academy_detail(client, db_session):
    user = _pending(db_session)
    academy = db_session.get(Academy, user.academy_id)
    db_session.add(SessionSetting(academy_id=academy.id, idle_timeout_minutes=7))
    db_session.commit()
    r = login(client, user.email)
    assert r.status_code == 200 and r.json()["redirect_to"] == "/pending"
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    for body, raw in ((r.json()["user"], r.text), (me.json(), me.text)):
        assert body["status"] == "pending"
        assert body["academy_id"] is None and body["academy_name"] is None
        assert academy.name not in raw and academy.join_code not in raw
    assert me.json()["idle_timeout_minutes"] == 30  # not the academy's own 7


@pytest.mark.parametrize("path", ["/api/tutor/schedule", "/api/tutor/dashboard", "/api/tutor/sessions/1",
                                  "/api/tutor/sessions/1/attendance", "/api/tutor/sessions/1/attendance/history",
                                  "/api/_probe/tutor"])
def test_pending_tutor_gets_account_pending(client, db_session, path):
    user = _pending(db_session)
    login(client, user.email)
    r = client.get(path)
    assert r.status_code == 403 and r.json()["error"]["code"] == "account_pending"
    assert "Horizon" not in r.text


def test_pending_tutor_cannot_write_attendance_or_use_other_roles_routes(client, db_session):
    user = _pending(db_session)
    login(client, user.email)
    put = client.put("/api/tutor/sessions/1/attendance", json={"records": [{"student_id": 1, "status": "present"}]})
    invite = client.post("/api/invitations", json={"email": "x@y.test", "full_name": "X", "role": "tutor"})
    platform = client.get("/api/platform/academies")
    for r in (put, invite, platform):
        assert r.status_code == 403 and r.json()["error"]["code"] == "account_pending"


def test_approval_opens_access_with_the_same_session(client, db_session):
    user = _pending(db_session)
    login(client, user.email)
    assert client.get("/api/_probe/tutor").status_code == 403
    user.status = UserStatus.ACTIVE
    db_session.commit()
    assert client.get("/api/_probe/tutor").status_code == 200
    assert client.get("/api/auth/me").json()["academy_name"] == "Horizon Tutoring Academy"


def test_pending_user_can_log_out(client, db_session):
    user = _pending(db_session)
    login(client, user.email)
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_platform_admin_is_active_by_default(client, db_session):
    make_user(db_session, email="boss@tutomax.test", role=Role.PLATFORM_ADMIN)
    assert db_session.query(User).one().status == UserStatus.ACTIVE
    assert login(client, "boss@tutomax.test").json()["redirect_to"] == "/platform"
