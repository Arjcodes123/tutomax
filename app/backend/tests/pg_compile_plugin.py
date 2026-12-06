"""S2-16 helper (not a test): compile every SQL statement a test run sends to SQLite for the PostgreSQL dialect.

    PYTHONPATH=tests python -m pytest -p pg_compile_plugin tests/test_billing_api.py -q      (from app/backend)
    (PowerShell:  $env:PYTHONPATH="tests"; python -m pytest -p pg_compile_plugin ... )

It does NOT run anything on PostgreSQL. It proves that each statement the code built has a PostgreSQL form (no construct
that only SQLite knows) and lists the raw text() statements, which it cannot judge, for a person to read. The report is
written to the file named in TUTOMAX_PG_REPORT (default: pg_compile_report.txt in the current folder).
"""
import os
from collections import Counter

import pytest
from sqlalchemy import event
from sqlalchemy.dialects import postgresql
from sqlalchemy.engine import Engine
from sqlalchemy.schema import ExecutableDDLElement
from sqlalchemy.sql.elements import TextClause

_seen: dict[str, int] = {}
_failed: dict[str, str] = {}
_raw: Counter = Counter()


def _record(conn, clauseelement, multiparams, params, execution_options):
    if isinstance(clauseelement, ExecutableDDLElement):
        return
    if isinstance(clauseelement, str) or isinstance(clauseelement, TextClause):
        _raw[" ".join(str(clauseelement).split())[:200]] += 1
        return
    try:
        sql = str(clauseelement.compile(dialect=postgresql.dialect()))
    except Exception as exc:  # a statement with no PostgreSQL form
        _failed[type(clauseelement).__name__ + ": " + str(exc)[:200]] = str(exc)
        return
    key = " ".join(sql.split())
    _seen[key] = _seen.get(key, 0) + 1


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session):
    event.listen(Engine, "before_execute", _record)


def pytest_sessionfinish(session, exitstatus):
    event.remove(Engine, "before_execute", _record)
    path = os.getenv("TUTOMAX_PG_REPORT", "pg_compile_report.txt")
    with open(path, "w", encoding="utf-8") as out:
        out.write(f"statement shapes compiled for PostgreSQL: {len(_seen)}\nstatements that failed to compile: {len(_failed)}\n")
        for message in _failed:
            out.write(f"  FAILED {message}\n")
        out.write(f"raw text() statements (read by a person): {len(_raw)}\n")
        for sql, n in _raw.most_common():
            out.write(f"  {n}x {sql}\n")
        # Constructs worth a second look on PostgreSQL even though they compile.
        suspects = [s for s in _seen if "GROUP BY" in s and "count(" not in s.lower() and "sum(" not in s.lower()]
        out.write(f"GROUP BY without an aggregate: {len(suspects)}\n")
        for s in suspects[:20]:
            out.write(f"  {s[:300]}\n")
