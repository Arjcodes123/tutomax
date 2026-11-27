## Javeria, Day 1 (Tue 3 Nov 2026)
**Done:**
- S1-08 email service in `app/backend/app/email/`: `base.py` (EmailMessage, EmailBackend, EmailError), `console.py` (writes `outbox/*.json`, plus `latest()/list_messages()/clear()` helpers for tests), `brevo.py` (stub, raises EmailError), `templates.py` (otp, invite, password_reset builders), `service.py` (EmailService, `get_email_service()` for FastAPI Depends, `set_email_service()` for test override, backend chosen by `EMAIL_BACKEND`, outbox dir overridable with `TUTOMAX_OUTBOX_DIR`), `__init__.py`.
- Tests: `app/backend/tests/test_email_service.py` (8 tests).
- Draft mock responses for Maneeha: `app/backend/app/invites/sample_responses.json`.
- The module has no imports from Abdul Rehman Javaid's code, so it works whatever his skeleton looks like.

**Tests/verification:** `python -m pytest tests/test_email_service.py` from `app/backend`: 8 passed. Only run before Abdul Rehman Javaid's `app/__init__.py` existed (it worked as a namespace package); need to re-run once his skeleton lands.
**Problems hit:** First attempt to create the files with one big shell heredoc failed on quoting, so I wrote the files one by one. Nothing lost. Naming a package `email` inside `app` is fine with absolute imports (`app.email`), but nobody should put `app/` itself on sys.path or it would shadow the stdlib.
**Blocked on:** S1-05/06/07 need S1-02 models (not there yet). Not started, only prepared.
**Asks (for teammates):**
- Abdul Rehman Javaid: when S1-02 is pushed, post the field names for Invitation, OtpCode, PasswordResetToken. I would like token stored hashed (sha256), `expires_at`, `used_at` and for OtpCode `attempts`, `last_sent_at`. Also tell me how I get a DB session (`deps.get_db`?) and the academy-admin RBAC dependency name.
- Abdul Rehman Javaid: please add a line to `main.py` later that includes my routers, or tell me to add it myself; also `outbox/` should go in `.gitignore`.
- Maneeha: sample responses are only drafts, shapes may change after Abdul Rehman Javaid's contract.
**Plan for tomorrow:** If S1-02 is in, start S1-05 (invitation create + accept) and S1-07; otherwise write logic and tests against a small interface and wait.
**Hours:** worked 3 of 4 planned (S1-08 is small, the rest was reading and prep).
