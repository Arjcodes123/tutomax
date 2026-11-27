# Tutomax (Sprint 1)

Tutor-academy management system. Sprint 1 covers login, invitation-based signup, OTP email verification,
forgot/reset password, the Teacher dashboard and tutor attendance entry. The step-by-step demo script is
`sprint/reports/demo-checklist.md`.

## 1. Requirements
- Python 3.13, Node 24, npm 11 (Windows tested)

## 1b. One-command dev start (Windows)
First time on a new machine (a fresh copy has no packages yet; `dev.cmd` does not install them):
```
python -m pip install -r app/backend/requirements.txt
cd app/frontend; npm install; cd ../..
```
Then:
```
dev.cmd                 # checks the dev DB (creates/seeds it if needed), frees stale ports, starts API :8000 and Vite :5173
dev.cmd -Reset          # delete the dev DB and re-seed first
dev.cmd -Stop           # stop the leftover API of this port (add -BackendPort N for another port)
dev.cmd -OutboxDir C:/temp/my-outbox   # private email outbox (same as setting TUTOMAX_OUTBOX_DIR)
dev.cmd -BackendPort 8010 -FrontendPort 5180   # when something else uses 8000/5173
```
Ctrl+C stops the frontend and the API. The API log is `.dev/backend-<port>.log.err`; the pid file is
`.dev/backend-<port>.pid`, one per backend port, so two runs on different ports do not stop each other.
In PowerShell type `.\dev.cmd` (with the `.\`); in cmd.exe `dev.cmd` is enough.
Running next to teammates in the same folder (or testing)? Use your own ports and a private database and outbox:
`$env:TUTOMAX_DATABASE_URL="sqlite:///C:/temp/me.db"; $env:TUTOMAX_OUTBOX_DIR="C:/temp/me-outbox"; .\dev.cmd -BackendPort 8043 -FrontendPort 5243`.
The login cookie is shared by all `localhost` ports, so sign out before switching between backends. The details below are what the script does.

## 2. Backend (`app/backend`)
```
cd app/backend
python -m pip install -r requirements.txt
python -m app.seed                                  # demo academies, users, classes, sessions
python -m uvicorn app.main:app --port 8000          # API docs at http://localhost:8000/docs
python -m pytest -q                                 # all backend tests
```
- Dev database: `app/backend/tutomax.db` (SQLite). There are no migrations in Sprint 1 (Alembic comes with
  PostgreSQL in Sprint 2). If a model changes the file becomes stale: the API now refuses to start and says so.
  Fix with one command: `python -m app.db.devdb reset` (deletes the file, recreates the tables, seeds).
  `python -m app.db.devdb status` tells you what is wrong. If the delete fails, an old uvicorn/pytest still has the
  file open (Windows): `dev.cmd -Stop` or close that terminal.
- Settings: `TUTOMAX_*` environment variables (see `app/core/config.py`). Production must set `TUTOMAX_SECRET_KEY`.
- Emails are never sent in dev: they are written to `app/backend/outbox/*.json` (or the folder in `TUTOMAX_OUTBOX_DIR`; the OTP is in `meta.otp`,
  invite and reset links are in the body).

## 3. Frontend (`app/frontend`)
```
cd app/frontend
npm install
npm run dev        # http://localhost:5173, /api is proxied to http://localhost:8000
npm run build      # type check and production build
```
Frontend tests: `npm test` (Vitest + Testing Library + axe). The Vite proxy target can be changed with the `API_TARGET`
environment variable (for example `$env:API_TARGET="http://localhost:8010"`). A mock API for working without the backend
is in `mocks/mock-api.mjs` (Maneeha's, details in her worklogs).

## 4. Demo accounts (created by `python -m app.seed`, also by `dev.cmd`)
All use the same dev password: the default in `app/backend/app/seed.py`, or `TUTOMAX_SEED_PASSWORD` if you set it before seeding.
| Role | Email | Lands on |
|---|---|---|
| Academy admin (Bright Minds) | admin@brightminds.test | `/admin/dashboard` (placeholder, Sprint 2) |
| Tutor | sana.rahim@brightminds.test | `/teacher/dashboard` (the main demo account) |
| Tutor (same academy, for "not your class") | imran.qureshi@brightminds.test | `/teacher/dashboard` |
| Student | zain.malik@brightminds.test (and 7 more) | `/home` (placeholder) |
| Parent | farah.malik@brightminds.test | `/home` (placeholder) |
| Platform admin (no academy) | platform.admin@tutomax.test | `/platform` (placeholder) |
| Tutor (other academy, Northside) | omar.sheikh@northside.test | `/teacher/dashboard` |

The seed builds sessions around "today"; on a Saturday or Sunday it rolls to the coming Monday. Seed for a fixed date with
`python -m app.seed 2026-11-11` (or `TUTOMAX_DEMO_TODAY`), then open `/teacher/dashboard?today=2026-11-11`.

## 5. Try the main flow (UI)
There is no admin screen yet (Sprint 2), so the invitation is created through the API.
1. Start everything: `.\dev.cmd`, open http://localhost:5173.
2. Log in as the admin in http://localhost:8000/docs (`POST /api/auth/login`), then `POST /api/invitations` with
   `{"email": "new.tutor@brightminds.test", "full_name": "New Tutor", "role": "tutor"}`.
3. Open the newest file in `app/backend/outbox/` (or your `TUTOMAX_OUTBOX_DIR`): the invite link is in the body.
   Open it, set a password, then type the OTP from the next outbox file (`meta.otp`).
4. You land on the Teacher dashboard. A brand-new tutor has no classes; use `sana.rahim@brightminds.test` to see data.
5. Forgot password: `/forgot-password`, take the link from the outbox, set a new password. Old sessions are then signed out.
The same flow, scripted, is `app/backend/tests/test_e2e_flows.py`.

## Sprint 1 status (Sat 14 Nov 2026, final day)
Honest summary of what a reader can rely on. "Accepted" means the Product Owner accepted it with a second person's written run
(Definition of Done in `sprint/PROTOCOL.md`); "built" is not the same.
- **Backlog:** 19 stories, 103 points (80 original plus 23 stretch added on Day 4). Product Owner pass on Day 10 (`sprint/reports/po-acceptance-final.md`):
  18 stories = **98 of 103 points accepted** (history: 69 on Day 7, 90 on Day 9). The one story not accepted by the PO at that pass is S1-15 (5 points, end-to-end check, this README, demo script).
  Abdul Rehman Javaid set S1-15 to Done on Day 10 (Javeria's rehearsal line per part, his own browser rehearsal, the Swagger dry run); the PO decides whether that counts, so 103 of 103 is not claimed here.
  Caveat on S1-15: the README run guide was followed on a clean copy only by its author, not by a second person.
- **Works (run, not only tested):** login for all five roles, invitation signup, OTP, forgot and reset password, teacher dashboard (schedule, roster),
  attendance entry, security hardening, dev tooling (`dev.cmd`, DB reset). Clicked in real Chrome by Abdul Rehman Javaid, Javeria, Maneeha and Qurat ul Ain (see `sprint/reports/integration-report-day09.md`).
- **Tests (final run, Day 10):** backend `python -m pytest -q` 209 passed; frontend `npm test` 65 passed (3 files); `npx tsc -b` clean; `npm run build` passes.
- **Repo hygiene:** no `.env`, key or token in the tree (pattern scan, Day 10); `.gitignore` covers databases, outbox, `.dev/`, `.env*`, `node_modules`, `dist`.
  Local files that exist but are ignored: `app/backend/tutomax.db` and `app/backend/outbox/` (dev data, delete before sharing a zip). There is no git repository in this folder, so the ignore rules were never checked with `git status`.
- **Not done / not verified:** admin UI for invitations, other dashboards (placeholders), grades, real email (Brevo never called), PostgreSQL and Alembic,
  deployment. Never checked by anyone: a real phone, a screen reader, a contrast tool, parallel submits, a literal `git clone`, Playwright. Details: section 8 and the integration report.
- **Not a production system:** public dev secret key, in-memory counters, dev-only demo clock.

## 6. Project layout
```
dev.cmd, scripts/dev.ps1      one-command dev start (API + Vite), per-port pid/log in .dev/
docs/api-contract.md          the API contract (v0.6) and its changelog
app/backend/app/
  core/ db/ models/ auth/ deps.py     config, database, models, login/logout/me, RBAC (Abdul Rehman Javaid)
  invites/ otp/ password_reset/ email/   invitation signup, OTP, reset, email service with outbox (Javeria)
  teacher_api.py seed.py              tutor schedule, roster, attendance, demo data (Qurat ul Ain)
app/backend/tests/            pytest (about 200 tests)
docs/sprint2-integration-notes.md   Sprint 2 prep (Javeria)
app/frontend/src/
  api/ auth/ components/ layouts/ pages/ lib/    client, auth context, design system, auth pages (Maneeha)
  teacher/                                       teacher portal: schedule, session, attendance (Qurat ul Ain)
  test/                                          Vitest tests
sprint/                       protocol, planning, standups, worklogs, reports (demo-checklist.md)
```

## 7. Demo script
See `sprint/reports/demo-checklist.md` (step by step, accounts, ports, what to say, what to do before and after).

## 8. Known limitations (Sprint 1, all agreed in review)
- Login lockout, OTP "fake miss" counters and the per-IP limits are in memory: one process only, a restart clears them. Behind
  the Vite proxy all browsers share one IP bucket (use `dev.cmd -NoIpLimits` for rehearsals, restart the API before the demo).
- The login lockout is per email: someone who knows an email can lock that user for 15 minutes.
- `/api/auth/forgot-password` answers about 20 ms faster for unknown emails (timing); identical body. Sprint 2.
- No real email provider in use: `EMAIL_BACKEND` is `console` by default. Javeria's Brevo adapter (`app/email/brevo.py`) is a spike, tested only against a mocked HTTP layer, never against the real Brevo API; the Sprint 1 call sites do not handle `EmailError` yet.
- `?today=` (demo clock) only works with `TUTOMAX_DEMO_MODE` set to exactly `1` (`true`, `yes`, `01` count as off). `dev.cmd` sets it. Never set it in production.
- Attendance: last write wins when two tabs correct the same mark; a session can be marked from the day it takes place
  (date only, server time zone). Deactivated students stay on the roster sheet (the enrollment decides).
- The dev secret key is public: set `TUTOMAX_SECRET_KEY` (the API logs a warning at start-up while it is the default).
- Admin, student, parent and platform-admin dashboards are placeholders ("coming soon"); invitations have no admin UI yet.
- Not tested in a real browser or on a real phone: see the worklogs (screen reader, parallel submits, Ctrl+C in dev.cmd).
- SQLite only, no migrations (Sprint 2: PostgreSQL and Alembic).
