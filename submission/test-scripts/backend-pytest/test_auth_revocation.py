"""Session revocation after a password change (S1-16, Abdul Rehman Javaid side): users.password_changed_at + `pwd` claim."""
from datetime import datetime, timedelta, timezone

from app.core.config import get_settings
from app.core.security import create_session_token, pwd_stamp, session_token_for
from tests.test_auth_api import PW, login, make_user


def _set_cookie(client, token):
    client.cookies.set(get_settings().cookie_name, token)


def test_never_changed_password_keeps_working(client, db_session):
    make_user(db_session)
    assert login(client).status_code == 200
    assert client.get("/api/auth/me").status_code == 200


def test_password_change_revokes_old_session_but_not_a_new_login(client, db_session):
    user = make_user(db_session)
    assert login(client).status_code == 200
    old_cookie = client.cookies.get(get_settings().cookie_name)
    assert client.get("/api/auth/me").status_code == 200

    user.password_changed_at = datetime.now(timezone.utc) + timedelta(seconds=5)  # what the reset flow will do
    db_session.commit()

    r = client.get("/api/auth/me")  # the old cookie, even though /me refreshed it a moment ago
    assert r.status_code == 401 and r.json()["error"]["code"] == "session_revoked"

    client.cookies.clear()
    assert login(client).status_code == 200  # a fresh login carries the new stamp
    assert client.get("/api/auth/me").status_code == 200
    _set_cookie(client, old_cookie)
    assert client.get("/api/auth/me").status_code == 401  # and the old cookie stays dead


def test_sliding_refresh_keeps_the_stamp(client, db_session):
    user = make_user(db_session)
    user.password_changed_at = datetime.now(timezone.utc) - timedelta(days=1)
    db_session.commit()
    assert login(client).status_code == 200
    for _ in range(3):  # every request re-issues the cookie; it must still be valid afterwards
        assert client.get("/api/auth/me").status_code == 200


def test_token_without_stamp_is_revoked_once_password_was_changed(client, db_session):
    user = make_user(db_session)
    user.password_changed_at = datetime.now(timezone.utc)
    db_session.commit()
    _set_cookie(client, create_session_token(user.id))  # pwd=0, as every pre-S1-16 cookie and Javeria's OTP router
    assert client.get("/api/auth/me").status_code == 401
    _set_cookie(client, session_token_for(user))
    assert client.get("/api/auth/me").status_code == 200


def test_pwd_stamp_reads_naive_sqlite_datetimes_as_utc():
    class U:  # SQLite returns naive datetimes
        password_changed_at = datetime(2026, 11, 6, 10, 0, 0)
    assert pwd_stamp(U()) == int(datetime(2026, 11, 6, 10, 0, 0, tzinfo=timezone.utc).timestamp())
    class V:
        password_changed_at = None
    assert pwd_stamp(V()) == 0
