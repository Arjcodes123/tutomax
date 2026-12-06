"""S2-23: the login lockout lives in the database (NFR-4): it survives a restart and old attempts are forgotten."""
from datetime import timedelta

from sqlalchemy.orm import sessionmaker

from app.auth import lockout
from app.models import LoginFailure
from app.models.base_mixins import utcnow
from test_auth_api import login, make_user


def bad(client, n, email="tutor@horizon.test"):
    for _ in range(n):
        assert login(client, email=email, password="bad-pass1").status_code == 401


def test_failures_are_stored_and_the_fifth_locks(client, db_session):
    make_user(db_session)
    bad(client, 4)
    assert lockout.count_rows(db_session) == 4
    assert lockout.seconds_locked(db_session, "tutor@horizon.test") == 0
    bad(client, 1)
    wait = lockout.seconds_locked(db_session, "tutor@horizon.test")
    assert 890 <= wait <= 901
    r = login(client)
    assert r.status_code == 429 and 890 <= r.json()["error"]["retry_after_seconds"] <= 901
    assert r.headers["retry-after"] == str(r.json()["error"]["retry_after_seconds"])


def test_the_lock_survives_a_restart(client, db_session):
    """A restart loses process memory; a new database session (a new process) must still see the lock."""
    make_user(db_session)
    bad(client, 5)
    fresh = sessionmaker(bind=db_session.get_bind())()
    try:
        assert lockout.seconds_locked(fresh, "tutor@horizon.test") > 0
    finally:
        fresh.close()


def test_the_lock_opens_when_the_oldest_failures_leave_the_window(db_session):
    now = utcnow()
    for minutes in (20, 16, 14, 10, 5, 1):  # two are older than 15 minutes: four count, so not locked
        db_session.add(LoginFailure(email="a@x.test", created_at=now - timedelta(minutes=minutes)))
    db_session.commit()
    assert lockout.seconds_locked(db_session, "a@x.test", now) == 0
    lockout.record_failure(db_session, "a@x.test", now)  # fifth counted failure: locked until the 14 minute one leaves
    wait = lockout.seconds_locked(db_session, "a@x.test", now)
    assert 55 <= wait <= 62, wait  # the oldest counted failure is 14 minutes old, so one minute to go


def test_old_rows_are_deleted_when_a_new_failure_is_written(db_session):
    now = utcnow()
    for i in range(20):
        db_session.add(LoginFailure(email=f"ghost{i}@x.test", created_at=now - timedelta(minutes=16)))
    db_session.commit()
    lockout.record_failure(db_session, "new@x.test", now)
    assert lockout.count_rows(db_session) == 1


def test_one_address_does_not_lock_another(client, db_session):
    make_user(db_session)
    make_user(db_session, email="other@horizon.test")
    bad(client, 5)
    assert login(client, email="other@horizon.test").status_code == 200


def test_an_unknown_address_is_locked_like_a_known_one(client):
    for _ in range(5):
        assert login(client, email="nobody@horizon.test", password="bad-pass1").status_code == 401
    r = login(client, email="nobody@horizon.test", password="bad-pass1")
    assert r.status_code == 429 and r.json()["error"]["code"] == "rate_limited"


def test_a_good_login_clears_the_count(client, db_session):
    make_user(db_session)
    bad(client, 4)
    assert login(client).status_code == 200
    assert lockout.count_rows(db_session) == 0
    bad(client, 4)  # a new count starts from zero
    assert login(client, password="bad-pass1").status_code == 401


# ---- Day 8: the burst (Javeria's run: 19 of 30 simultaneous wrong guesses were checked, at most 5 may be) ----
def test_a_burst_of_wrong_guesses_checks_at_most_five(tmp_path, monkeypatch):
    """30 wrong guesses from 30 threads, each with its own database session on a shared database FILE (not the
    in-memory test session). Exactly 5 reach the password check; 25 are refused with 429 before it."""
    import threading

    from fastapi.testclient import TestClient

    import importlib
    auth_router = importlib.import_module("app.auth.router")
    from app.db.base import Base
    from app.db.session import get_db, make_engine
    from app.main import app

    engine = make_engine(f"sqlite:///{(tmp_path / 'burst.db').as_posix()}")
    Base.metadata.create_all(engine)
    make = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with make() as s:
        from test_auth_api import make_user
        make_user(s)

    checked = []
    real_verify = auth_router.verify_password

    def counting_verify(plain, hashed):
        checked.append(1)
        return real_verify(plain, hashed)

    monkeypatch.setattr(auth_router, "verify_password", counting_verify)

    def own_session():
        s = make()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = own_session
    try:
        client = TestClient(app)
        results, gate = [], threading.Barrier(30)

        def guess():
            gate.wait()
            results.append(client.post("/api/auth/login", json={"email": "tutor@horizon.test",
                                                                "password": "bad-pass1"}).status_code)

        threads = [threading.Thread(target=guess) for _ in range(30)]
        [t.start() for t in threads]
        [t.join() for t in threads]
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
    assert len(results) == 30
    assert results.count(401) == 5 and results.count(429) == 25, sorted(results)
    assert len(checked) == 5


def test_a_wrong_guess_never_gets_more_than_five_slots_one_by_one(client, db_session):
    make_user(db_session)
    codes = [login(client, password="bad-pass1").status_code for _ in range(8)]
    assert codes == [401] * 5 + [429] * 3
    assert lockout.count_rows(db_session) == 5  # refused attempts write nothing, so the lock does not grow


def test_a_right_password_with_a_disabled_account_gives_the_slot_back(client, db_session):
    make_user(db_session, active=False)
    assert login(client).status_code == 403
    assert lockout.count_rows(db_session) == 0
