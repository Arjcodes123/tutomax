"""Dev database lifecycle (S1-19). Owner: Abdul Rehman Javaid.

    python -m app.db.devdb status   # which file, which tables/columns are missing (exit 1 if stale)
    python -m app.db.devdb reset    # delete the SQLite file, recreate the schema, run the seed
    python -m app.db.devdb reset --no-seed

SQLite dev files are still rebuilt by reset (the data is only the seed); the new file is stamped with the newest
migration. Every other database is built and changed by Alembic only (S2-16, app/backend/migrations).
`schema_problems` is what stops the "no such column" surprise: the API refuses to start on an out-of-date file
and prints the one command that fixes it.
"""
import sys
from pathlib import Path

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine, make_url

import app.models  # noqa: F401  (registers tables)
from app.db.base import Base

FIX_HINT = "Fix: stop the server, then run  python -m app.db.devdb reset  (from app/backend)."


MIGRATE_HINT = "Fix: run  python -m alembic upgrade head  (from app/backend)."
ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"


def fix_hint(engine: Engine) -> str:
    return FIX_HINT if engine.dialect.name == "sqlite" else MIGRATE_HINT


def alembic_config(url: str):
    """Alembic settings for one database (used by reset and by the tests)."""
    from alembic.config import Config
    config = Config(str(ALEMBIC_INI), attributes={"quiet": True})
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return config


def schema_problems(engine: Engine) -> list[str]:
    """Differences between the models and the real database: missing tables and missing columns.
    (Extra columns or tables are not a problem for the running code.)"""
    insp = inspect(engine)
    existing = set(insp.get_table_names())
    problems: list[str] = []
    for table in Base.metadata.sorted_tables:
        if table.name not in existing:
            problems.append(f"missing table {table.name}")
            continue
        have = {c["name"] for c in insp.get_columns(table.name)}
        for col in table.columns:
            if col.name not in have:
                problems.append(f"missing column {table.name}.{col.name}")
        if engine.dialect.name == "sqlite" and table.dialect_options["sqlite"]["autoincrement"]:
            with engine.connect() as c:
                sql = c.execute(text("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = :name"),
                                {"name": table.name}).scalar()
            if "AUTOINCREMENT" not in (sql or "").upper():
                problems.append(f"table {table.name} would reuse deleted ids (created without AUTOINCREMENT)")
    return problems


def sqlite_file(url: str) -> Path | None:
    """The database file for a file-based SQLite URL, else None (memory DB or other database)."""
    u = make_url(url)
    if u.get_backend_name() != "sqlite" or not u.database or u.database == ":memory:":
        return None
    return Path(u.database)


def reset(url: str, seed_data: bool = True) -> str:
    """Delete the dev SQLite file and rebuild it. Only ever touches a file-based SQLite database."""
    path = sqlite_file(url)
    if path is None:
        raise SystemExit("Refusing to reset: the database is not a SQLite file (this script is dev-only).")
    removed = False
    for suffix in ("", "-wal", "-shm", "-journal"):
        p = Path(str(path) + suffix)
        if p.exists():
            try:
                p.unlink()
                removed = removed or suffix == ""
            except PermissionError:
                raise SystemExit(
                    f"Cannot delete {p}: another program has it open (usually an old uvicorn or pytest). "
                    "Stop it first (scripts\\dev.ps1 -Stop, or close the terminal running the server).")
    from app.db.session import make_engine
    from sqlalchemy.orm import sessionmaker
    engine = make_engine(url)
    Base.metadata.create_all(engine)
    from alembic import command
    command.stamp(alembic_config(url), "head")
    msg = f"{'Deleted and recreated' if removed else 'Created'} {path} ({len(Base.metadata.tables)} tables)."
    if seed_data:
        from app.seed import seed
        with sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)() as db:
            result = seed(db)
        msg += f" Seed: {result}."
    engine.dispose()
    return msg


def main(argv: list[str]) -> int:
    from app.core.config import get_settings
    from app.db.session import make_engine

    cmd = argv[0] if argv else "status"
    url = get_settings().database_url
    if cmd == "reset":
        print(reset(url, seed_data="--no-seed" not in argv))
        return 0
    if cmd in ("status", "check"):
        path = sqlite_file(url)
        if path is not None and not path.exists():
            print(f"No database file yet ({path}). Run: python -m app.db.devdb reset")
            return 2
        engine = make_engine(url)
        problems = schema_problems(engine)
        print(f"Database: {path or url}")
        if problems:
            engine.dispose()
            print("OUT OF DATE: " + "; ".join(problems))
            print(fix_hint(engine))
            return 1
        with engine.connect() as c:
            users = c.execute(text("SELECT count(*) FROM users")).scalar()
        engine.dispose()
        if users == 0:
            print("Schema is up to date but the database has no users (nobody can log in). Run: python -m app.seed")
            return 3
        print(f"Schema is up to date, {users} users.")
        return 0
    print(__doc__)
    return 64


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
