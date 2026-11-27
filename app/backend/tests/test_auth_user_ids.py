"""A deleted account's id is never given to the next account, so its session cookie cannot open someone else's
(Javeria's finding, Sprint 2 Day 1; needed before S2-07 reject, which deletes the account)."""
import pytest
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.devdb import schema_problems
from app.db.session import make_engine
from app.models import User, UserStatus
from test_auth_api import PW, login, make_user


@pytest.mark.parametrize("pending", [True, False])
def test_old_cookie_does_not_open_the_next_account(client, db_session, pending):
    make_user(db_session, email="first@horizon.test")
    doomed = make_user(db_session, email="rejected@horizon.test")
    if pending:
        doomed.status = UserStatus.PENDING
        db_session.commit()
    old_id = doomed.id
    assert login(client, "rejected@horizon.test").status_code == 200
    assert client.get("/api/auth/me").json()["id"] == old_id

    db_session.delete(doomed)  # what reject does
    db_session.commit()
    newcomer = make_user(db_session, email="newcomer@horizon.test")

    assert newcomer.id > old_id
    r = client.get("/api/auth/me")  # still carrying the deleted account's cookie
    assert r.status_code == 401 and r.json()["error"]["code"] == "not_authenticated"


def test_ids_are_not_reused_even_when_the_table_is_emptied(tmp_path):
    engine = make_engine(f"sqlite:///{(tmp_path / 'ids.db').as_posix()}")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as db:
        first = make_user(db, email="a@horizon.test").id
        db.query(User).delete()
        db.commit()
    with sessionmaker(bind=engine, expire_on_commit=False)() as db:  # also after the connection was given back
        assert make_user(db, email="c@horizon.test").id > first
    engine.dispose()


def test_a_database_made_before_the_fix_is_reported_as_stale():
    engine = make_engine("sqlite://")
    Base.metadata.create_all(engine)
    assert schema_problems(engine) == []
    with engine.begin() as c:
        sql = c.execute(text("SELECT sql FROM sqlite_master WHERE name = 'users'")).scalar()
        assert "AUTOINCREMENT" in sql
        c.execute(text("PRAGMA foreign_keys=OFF"))
        c.execute(text("DROP TABLE users"))
        c.execute(text(sql.replace(" AUTOINCREMENT", "")))
    assert any("reuse deleted ids" in p for p in schema_problems(engine))
