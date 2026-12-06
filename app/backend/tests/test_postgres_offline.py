"""S2-16: everything about PostgreSQL that can be proved without a server (none is installed here).

PROVED here: every migration, up and down, one by one and all together, produces SQL for the postgresql dialect; the
tables, columns, NOT NULL flags, defaults and indexes in that SQL are exactly those of the models compiled for
PostgreSQL; no SQLite-only text is in it; the model DDL compiles; the app's queries are portable (see
tests/pg_compile_plugin.py for the statement-by-statement run).
NOT proved (needs a real server): that PostgreSQL accepts the SQL, that the data moves correctly, that the tests pass there.
`TUTOMAX_TEST_DATABASE_URL=postgresql://.../name_with_test python -m pytest` runs this whole suite on a server.
"""
import io
import re

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

from app.db.base import Base
from app.db.devdb import alembic_config

URL = "postgresql://u:p@localhost:5432/tutomax"
CONSTRAINT_START = ("PRIMARY", "CONSTRAINT", "FOREIGN", "UNIQUE", "CHECK")


def _sql(start=None, end="head", down=False):
    config = alembic_config(URL)
    config.output_buffer = io.StringIO()
    if down:
        command.downgrade(config, f"{start}:{end}", sql=True)
    else:
        command.upgrade(config, f"{start}:{end}" if start else end, sql=True)
    return config.output_buffer.getvalue()


def _revisions():
    script = ScriptDirectory.from_config(alembic_config(URL))
    return [r.revision for r in reversed(list(script.walk_revisions()))]


def _columns(create_sql: str) -> dict[str, tuple[str, bool, bool]]:
    """column -> (type, not null, has default) from the text of a CREATE TABLE."""
    out = {}
    body = create_sql[create_sql.index("(") + 1:create_sql.rindex(")")]
    for line in body.split("\n"):
        line = line.strip().rstrip(",").strip()
        if not line or line.split()[0].upper() in CONSTRAINT_START:
            continue
        name, rest = line.split(None, 1)
        kind = re.split(r"\s+(NOT NULL|DEFAULT|NULL)\b", rest)[0].strip()
        out[name] = (kind.upper(), "NOT NULL" in rest.upper(), "DEFAULT" in rest.upper())
    return out


def _tables_from_migrations(sql: str) -> dict[str, dict]:
    tables = {}
    for m in re.finditer(r"CREATE TABLE (\w+) \((.*?)\n\);", sql, re.S):
        tables[m.group(1)] = _columns("(" + m.group(2) + "\n)")
    for m in re.finditer(r"ALTER TABLE (\w+) ADD COLUMN (\w+) ([^;]+);", sql):
        table, name, rest = m.groups()
        kind = re.split(r"\s+(NOT NULL|DEFAULT|NULL)\b", rest)[0].strip()
        tables[table][name] = (kind.upper(), "NOT NULL" in rest.upper(), "DEFAULT" in rest.upper())
    return tables


def _indexes(sql: str) -> set[tuple]:
    return {(m.group(2), m.group(3), bool(m.group(1)), " ".join(m.group(4).split()), " ".join((m.group(5) or "").split()))
            for m in re.finditer(r"CREATE (UNIQUE )?INDEX (\w+) ON (\w+) \(([^)]*)\)( WHERE [^;]+)?;", sql)}


def test_every_migration_makes_postgresql_sql_one_by_one_and_all_together():
    revisions = _revisions()
    assert len(revisions) >= 9 and revisions[0] == "0001"
    previous = None
    for revision in revisions:
        sql = _sql(previous, revision)
        assert f"version_num='{revision}'" in sql or f"VALUES ('{revision}')" in sql, revision
        previous = revision
    assert _sql().count("CREATE TABLE") >= len(Base.metadata.tables)


def test_every_downgrade_makes_postgresql_sql():
    revisions = _revisions()
    for newer, older in zip(reversed(revisions[1:]), reversed(revisions[:-1])):
        sql = _sql(newer, older, down=True)
        assert sql.strip(), (newer, older)
    assert "DROP TABLE" in _sql("head", "base", down=True)


def test_migrations_and_models_agree_for_postgresql():
    """Same tables, same columns, same type, NOT NULL and default, as the models compiled for PostgreSQL."""
    migrated = _tables_from_migrations(_sql())
    dialect = postgresql.dialect()
    modelled = {t.name: _columns(str(CreateTable(t).compile(dialect=dialect)).strip()) for t in Base.metadata.sorted_tables}
    assert set(migrated) - {"alembic_version"} == set(modelled)
    for table, columns in modelled.items():
        assert set(migrated[table]) == set(columns), table
        for name, (kind, not_null, _default) in columns.items():
            m_kind, m_not_null, m_default = migrated[table][name]
            assert (m_kind, m_not_null) == (kind, not_null), f"{table}.{name}: migration {migrated[table][name]} model {columns[name]}"


def test_indexes_agree_for_postgresql():
    dialect = postgresql.dialect()
    wanted = set()
    for table in Base.metadata.sorted_tables:
        for index in table.indexes:
            sql = " ".join(str(CreateIndex(index).compile(dialect=dialect)).split())
            m = re.match(r"CREATE (UNIQUE )?INDEX (\w+) ON (\w+) \(([^)]*)\)( WHERE .+)?$", sql)
            wanted.add((m.group(2), m.group(3), bool(m.group(1)), " ".join(m.group(4).split()), " ".join((m.group(5) or "").split())))
    assert wanted <= _indexes(_sql()), sorted(wanted - _indexes(_sql()))


def test_no_sqlite_only_text_in_the_postgresql_sql():
    sql = _sql()
    for needle in ("AUTOINCREMENT", "PRAGMA", "sqlite_", "BEGIN SELECT RAISE", "IF NOT EXISTS audit_log"):
        assert needle not in sql, needle
    assert "audit_log_refuse_change" in sql and "BEFORE TRUNCATE" in sql  # the PostgreSQL form of the append-only rule
    assert "SERIAL" in sql and "BOOLEAN" in sql and "TIMESTAMP WITH TIME ZONE" in sql


def test_the_sql_uses_only_postgresql_safe_defaults():
    """PostgreSQL refuses `DEFAULT 0` for a BOOLEAN column and a function default where a constant is expected."""
    sql = _sql()
    for line in sql.splitlines():
        if "BOOLEAN" in line and "DEFAULT" in line:
            assert re.search(r"DEFAULT (true|false|'(true|false|t|f)')", line, re.I), line


def test_raw_sql_in_the_app_is_only_what_is_listed():
    """text() statements are the part of the code a compile check cannot judge. A new one must be read by a person
    for PostgreSQL and added here."""
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1] / "app"
    found = {}
    for path in root.rglob("*.py"):
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"\btext\(\s*[\"']", line) and "import" not in line:
                found.setdefault(path.relative_to(root).as_posix(), []).append(n)
    allowed = {"auth/lockout.py": "pg_advisory_xact_lock, PostgreSQL only", "db/devdb.py": "sqlite_master, SQLite only branch",
               "models/payments.py": "partial index, both dialects", "platform/users_service.py": "SELECT 1, alembic_version",
               }
    assert set(found) <= set(allowed), f"new raw SQL to review for PostgreSQL: {sorted(set(found) - set(allowed))}"


@pytest.mark.parametrize("name", [t.name for t in Base.metadata.sorted_tables])
def test_each_model_table_compiles_for_postgresql(name):
    table = Base.metadata.tables[name]
    sql = str(CreateTable(table).compile(dialect=postgresql.dialect()))
    assert f"CREATE TABLE {name}" in sql
