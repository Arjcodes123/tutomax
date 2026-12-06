# Tutomax backend

Run from `app/backend`:

- Install: `python -m pip install -r requirements.txt`
- Dev server: `python -m uvicorn app.main:app --reload --port 8000` (docs at http://localhost:8000/docs)
- Tests: `python -m pytest -q`. The same tests on PostgreSQL (needs a server and an empty database whose name contains "test"):
  `TUTOMAX_TEST_DATABASE_URL=postgresql://user:pass@host/tutomax_test python -m pytest -q`.
  What was checked for PostgreSQL without a server: `tests/test_postgres_offline.py`, and `tests/pg_compile_plugin.py`
  (`PYTHONPATH=tests python -m pytest -p pg_compile_plugin <tests>` compiles every statement a test run sends, for PostgreSQL).
- Seed demo data: `python -m app.seed` (idempotent).
- Dev DB lifecycle: `python -m app.db.devdb status` (is the file in sync with the models?),
  `python -m app.db.devdb reset` (delete, recreate, seed) and `python -m app.db.devdb reset --no-seed` (delete, recreate, empty).
  The API refuses to start on a stale file and prints this fix. From the repo root, `dev.cmd` does check, reset-if-needed and
  start in one go; `dev.cmd -Empty` starts from an empty database with only a Platform Admin.
- Migrations: `python -m alembic upgrade head`, `python -m alembic check` (head is `0010`). Any database but SQLite gets its tables from them only.
- First Platform Admin: `python -m app.platform.create_admin --email you@example.test --name "Your Name"` (password asked, or `TUTOMAX_PLATFORM_ADMIN_PASSWORD`; `--if-none` for start-up scripts).
- Daily jobs: `python -m app.billing.generate`, `python -m app.notifications.send`.
- Settings via `TUTOMAX_*` env vars (see `app/core/config.py` and `../../.env.example`). `TUTOMAX_ENV=production` turns on the start-up guard. Dev DB: `tutomax.db` (SQLite).
- Deployment: `../../docs/launch-checklist.md`.
