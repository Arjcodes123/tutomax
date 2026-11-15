# Tutomax backend

Run from `app/backend`:

- Install: `python -m pip install -r requirements.txt`
- Dev server: `python -m uvicorn app.main:app --reload --port 8000` (docs at http://localhost:8000/docs)
- Tests: `python -m pytest -q`
- Seed demo data: `python -m app.seed` (idempotent).
- Dev DB lifecycle (S1-19): `python -m app.db.devdb status` (is the file in sync with the models?) and
  `python -m app.db.devdb reset` (delete, recreate, seed). The API refuses to start on a stale file and prints this
  fix. From the repo root, `dev.cmd` does check, reset-if-needed and start in one go. No Alembic in Sprint 1.
- Settings via `TUTOMAX_*` env vars (see `app/core/config.py`). Dev DB: `tutomax.db` (SQLite).
