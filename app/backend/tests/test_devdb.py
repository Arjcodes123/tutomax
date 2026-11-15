"""Dev database lifecycle (S1-19): stale-schema detection and the reset script."""
import sqlite3

import pytest
from sqlalchemy import text

from app.db.base import Base
from app.db.devdb import reset, schema_problems, sqlite_file
from app.db.session import make_engine


def test_fresh_schema_has_no_problems():
    e = make_engine("sqlite://")
    Base.metadata.create_all(e)
    assert schema_problems(e) == []


def test_missing_column_and_table_are_reported():
    e = make_engine("sqlite://")
    Base.metadata.create_all(e)
    with e.begin() as c:
        c.execute(text("PRAGMA foreign_keys=OFF"))
        c.execute(text("ALTER TABLE users DROP COLUMN password_changed_at"))
        c.execute(text("DROP TABLE otp_codes"))
    problems = schema_problems(e)
    assert "missing column users.password_changed_at" in problems
    assert any(p.startswith("missing table") for p in problems)


def test_reset_rebuilds_a_stale_file_and_seeds(tmp_path):
    db = tmp_path / "dev.db"
    con = sqlite3.connect(db)  # an old file from "before" a model change: one stale table only
    con.execute("CREATE TABLE academies (id INTEGER PRIMARY KEY, name TEXT)")
    con.commit(); con.close()
    url = f"sqlite:///{db.as_posix()}"
    e = make_engine(url)
    assert schema_problems(e)
    e.dispose()
    msg = reset(url)
    assert "Seed" in msg
    e = make_engine(url)
    assert schema_problems(e) == []
    with e.connect() as c:
        assert c.execute(text("SELECT count(*) FROM users")).scalar() > 0
    e.dispose()


def test_reset_refuses_non_file_databases():
    assert sqlite_file("sqlite://") is None
    with pytest.raises(SystemExit):
        reset("sqlite://")
    with pytest.raises(SystemExit):
        reset("postgresql://u:p@localhost/tutomax")
