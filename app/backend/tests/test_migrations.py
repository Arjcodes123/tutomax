"""S2-16: a fresh database made by the migrations alone matches the models. Run on SQLite; the PostgreSQL SQL is only
generated (offline), not executed, because no PostgreSQL server is installed on the team's machine."""
import io

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from app.core.config import database_url
from app.db.base import Base
from app.db.devdb import alembic_config, reset, schema_problems
from app.db.session import create_dev_schema, make_engine

FIX = ("Models and migrations differ. From app/backend, with TUTOMAX_DATABASE_URL pointing at a NEW EMPTY SQLite "
       "file (not the dev database):\n  python -m alembic upgrade head\n"
       '  python -m alembic revision --autogenerate -m "what changed"')


def _url(tmp_path, name):
    return f"sqlite:///{(tmp_path / name).as_posix()}"


def _shape(engine) -> dict:
    """Also what Alembic's own comparison can miss: check constraints and AUTOINCREMENT."""
    insp = inspect(engine)
    out = {}
    for table in sorted(set(insp.get_table_names()) - {"alembic_version"}):
        with engine.connect() as c:
            sql = c.execute(text("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = :n"),
                            {"n": table}).scalar()
        out[table] = {
            "columns": sorted((c["name"], str(c["type"]), c["nullable"], str(c["default"]))
                              for c in insp.get_columns(table)),
            "pk": insp.get_pk_constraint(table)["constrained_columns"],
            "fks": sorted((tuple(f["constrained_columns"]), f["referred_table"]) for f in insp.get_foreign_keys(table)),
            "unique": sorted(tuple(u["column_names"]) for u in insp.get_unique_constraints(table)),
            "indexes": sorted((i["name"], tuple(i["column_names"]), bool(i["unique"]))
                              for i in insp.get_indexes(table)),
            "checks": sorted(" ".join(k["sqltext"].split()) for k in insp.get_check_constraints(table)),
            "autoincrement": "AUTOINCREMENT" in sql.upper(),
        }
    return out


def test_upgrade_gives_exactly_the_model_schema(tmp_path):
    migrated, created = _url(tmp_path, "migrated.db"), _url(tmp_path, "created.db")
    command.upgrade(alembic_config(migrated), "head")
    a, b = make_engine(migrated), make_engine(created)
    Base.metadata.create_all(b)
    assert _shape(a) == _shape(b), FIX
    assert schema_problems(a) == []
    assert _shape(a)["users"]["autoincrement"] is True
    a.dispose()
    b.dispose()
    command.check(alembic_config(migrated))  # raises if autogenerate would still change something


def test_there_is_one_head_and_downgrade_removes_everything(tmp_path):
    url = _url(tmp_path, "down.db")
    config = alembic_config(url)
    assert len(ScriptDirectory.from_config(config).get_heads()) == 1, "two migration heads: fix down_revision"
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    engine = make_engine(url)
    assert set(inspect(engine).get_table_names()) <= {"alembic_version"}
    engine.dispose()
    command.upgrade(config, "head")  # and up again


def test_migrated_database_works_with_the_app_models(tmp_path):
    from sqlalchemy.orm import sessionmaker

    from app.seed import seed
    url = _url(tmp_path, "seeded.db")
    command.upgrade(alembic_config(url), "head")
    engine = make_engine(url)
    with sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)() as db:
        assert seed(db, password="Test-pass-1")["academies"] == 2
    engine.dispose()


def test_dev_reset_stamps_the_newest_revision(tmp_path):
    url = _url(tmp_path, "dev.db")
    reset(url, seed_data=False)
    engine = make_engine(url)
    with engine.connect() as c:
        stamped = c.execute(text("SELECT version_num FROM alembic_version")).scalar()
    engine.dispose()
    assert stamped == ScriptDirectory.from_config(alembic_config(url)).get_current_head()
    command.upgrade(alembic_config(url), "head")  # nothing to do, and no "table already exists"


@pytest.mark.parametrize("given", ["postgres://u:p@db.example:5432/tutomax",
                                   "postgresql://u:p@db.example:5432/tutomax"])
def test_postgres_addresses_use_the_installed_driver(given):
    assert database_url(given) == "postgresql+psycopg://u:p@db.example:5432/tutomax"
    assert database_url("sqlite://") == "sqlite://"


def test_postgresql_sql_can_be_generated():
    """Offline only: shows the migration compiles for PostgreSQL. It does NOT show that a server accepts it."""
    config = alembic_config("postgresql://u:p@localhost:5432/tutomax")
    config.output_buffer = io.StringIO()
    command.upgrade(config, "head", sql=True)
    sql = config.output_buffer.getvalue()
    for table in Base.metadata.tables:
        assert f"CREATE TABLE {table} " in sql
    assert "SERIAL" in sql and "AUTOINCREMENT" not in sql
    assert "TIMESTAMP WITH TIME ZONE" in sql and "ck_user_academy_matches_role" in sql


def test_only_sqlite_is_created_without_migrations(monkeypatch):
    calls = []
    monkeypatch.setattr(Base.metadata, "create_all", lambda engine: calls.append(engine.dialect.name))
    create_dev_schema(make_engine("sqlite://"))
    create_dev_schema(make_engine("postgresql://u:p@localhost:1/tutomax"))  # no connection is opened
    assert calls == ["sqlite"]
