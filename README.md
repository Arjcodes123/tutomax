# Tutomax

Tutor-academy management system (SRS v1.1). Sprint 1 built login, accounts by invitation, OTP email verification,
forgot/reset password, the Teacher dashboard and tutor attendance. Sprint 2 (running, 26 Nov to 5 Dec 2026) adds the
Platform Admin, tutor sign-up with an academy code and the Academy Admin area. State of each part: "Sprint 2 so far"
below. Records: `sprint/sprint2/`.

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
dev.cmd -Empty          # demo from nothing: delete the dev DB, NO seed data, create the Platform Admin, start everything
dev.cmd -Empty -AdminEmail me@example.test -AdminName "My Name"   # your own Platform Admin address and name
dev.cmd -Stop           # stop the leftover API of this port (add -BackendPort N for another port)
dev.cmd -OutboxDir C:/temp/my-outbox   # private email outbox (same as setting TUTOMAX_OUTBOX_DIR)
dev.cmd -BackendPort 8010 -FrontendPort 5180   # when something else uses 8000/5173
```
`dev.cmd -Empty` is the way to see the product as a new customer would: the database holds one account, the Platform Admin
(default `platform.admin@tutomax.test`, or the address you give). The password is asked once, typed hidden, and is not printed
or saved; to skip the question set `TUTOMAX_PLATFORM_ADMIN_PASSWORD` first (8 or more characters, a letter and a digit). Then
sign in at http://localhost:5173 and follow 5.2 on: onboard an academy, accept the admin invitation from the outbox file, add
tutors and students by invitation or by the academy code. `-Empty` deletes the SQLite dev file, so it refuses a PostgreSQL
`TUTOMAX_DATABASE_URL`. Plain `.\dev.cmd` (seeded, with the demo accounts of section 4) still works as before.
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
- Dev database: `app/backend/tutomax.db` (SQLite). If a model changes the file becomes stale: the API refuses to start
  and says so. Fix with one command: `python -m app.db.devdb reset` (deletes the file, recreates the tables, seeds).
  `python -m app.db.devdb status` tells you what is wrong. If the delete fails, an old uvicorn/pytest still has the
  file open (Windows): `dev.cmd -Stop` or close that terminal.
  **After pulling the Day 3 changes (30 Nov) reset once** (`.\dev.cmd -Reset`).
- Running `pytest` before the first `dev.cmd` can leave an empty `tutomax.db`; `dev.cmd` then says it is empty and
  seeds it. That is expected.
- Migrations and PostgreSQL (S2-16): SQLite needs nothing extra. For another database set
  `TUTOMAX_DATABASE_URL=postgresql://user:password@host:5432/tutomax` and run `python -m alembic upgrade head` before
  starting the API (it does not create tables there itself). After a model change add a migration (contract section 14);
  head is `0010`. **PostgreSQL has never run**: no server is installed on the team's machine. What is proved without one (SQL
  generated for every migration, models against migrations, the code's statements compiled for PostgreSQL) and what still
  needs a server is listed in `docs/launch-checklist.md` section 6.
- Settings: `TUTOMAX_*` environment variables (see `app/core/config.py` and `.env.example`). With `TUTOMAX_ENV=production` the API
  refuses to start on the public dev key, demo mode, an insecure cookie or a non-https `TUTOMAX_FRONTEND_URL`.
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
| Academy admin (Bright Minds) | admin@brightminds.test | `/admin/dashboard` (dashboard, classes, fees, reports, notifications, audit trail) |
| Tutor | sana.rahim@brightminds.test | `/teacher/dashboard` (the main demo account) |
| Tutor (same academy, for "not your class") | imran.qureshi@brightminds.test | `/teacher/dashboard` |
| Student | zain.malik@brightminds.test (and 7 more) | `/home` (student or parent dashboard) |
| Parent | farah.malik@brightminds.test | `/home` (student or parent dashboard) |
| Platform admin (no academy) | platform.admin@tutomax.test | `/platform` (academies, users, health) |
| Tutor (other academy, Northside) | omar.sheikh@northside.test | `/teacher/dashboard` |

The seed builds sessions around "today"; on a Saturday or Sunday it rolls to the coming Monday. Seed for a fixed date with
`python -m app.seed 2026-11-11` (or `TUTOMAX_DEMO_TODAY`), then open `/teacher/dashboard?today=2026-11-11`.

## 5. Try the main flows (UI)
Start everything with `.\dev.cmd` and open http://localhost:5173. Emails are files in `app/backend/outbox/` (or your
`TUTOMAX_OUTBOX_DIR`): the newest file has the invite or reset link in its body, a code is in `meta.otp`.
**One browser holds one session for every `localhost` port**, including `/docs`: sign out (or use a private window)
before you continue as another person.

### 5.1 Setup command: a Platform Admin (works on an empty database)
```
cd app/backend
python -m app.platform.create_admin --email you@example.test --name "Your Name"
```
It asks for the password twice (8 characters or more, a letter and a digit). For scripts, set
`TUTOMAX_PLATFORM_ADMIN_PASSWORD` instead. The seed also has `platform.admin@tutomax.test`.

### 5.2 Onboard an academy
1. Sign in as the Platform Admin: you land on `/platform`. Choose **+ Onboard Academy**: name, currency, tax rate,
   the first admin's name and email.
2. Note the **academy code** on the confirmation. Sign out.
3. Open the invite link from the outbox, set a password, enter the code from the next outbox file: you are the new
   Academy Admin.
4. On the academy's page the Platform Admin can send that invitation again (until the admin exists), suspend the
   academy (its users are stopped at login and at their next click) and reactivate it.

### 5.3 Invite a tutor
1. Signed in as the Academy Admin, open **Users & Invitations** (`/admin/users`), enter the tutor's name and email and choose
   the role Tutor (students and parents are invited the same way). The invitation is a file in the outbox.
2. Sign out. Open the invite link from the outbox. Set a password and fill in
   **LinkedIn profile**, which every tutor must give: the form is `linkedin.com/in/your-name` (company pages are
   refused; the address is never opened by Tutomax). Then type the code from the next outbox file.
3. You land on the Teacher dashboard. A new tutor has no classes; use `sana.rahim@brightminds.test` to see data.

### 5.4 Tutor sign-up with an academy code
1. Get a code: from 5.2, or for a seeded academy from its page under `/platform`.
2. Signed out, open `/signup` (linked from the login page): name, email, password twice, LinkedIn profile, academy code.
3. Enter the code from the outbox. The **Waiting for approval** page appears and names no academy.
4. The Academy Admin sees the request under **Join Requests** (`/admin/join-requests`) and approves or rejects it; until then the account stays pending.
If the code page is closed before the code is entered, signing in says "Incorrect email or password": sign up again,
which replaces the unfinished sign-up and sends a new code.

### 5.5 Forgot password
`/forgot-password`, take the link from the outbox, set a new password. Old sessions are then signed out.

The invitation flow, scripted, is `app/backend/tests/test_e2e_flows.py`.

## Sprint 2 so far (Day 8, Sat 5 Dec 2026, Review day)
Built is not accepted: a story is Done only with a second person's written run (records in `sprint/sprint2/`).
- Built (state per story: `sprint/sprint2/state/*.json`): Platform Admin (academies, users across academies, system health), tutor sign-up and approval,
  invitations, classes, terms, enrollment and transfer, attendance, grades, fee structures and invoices, test-mode payments, parent links and
  dashboard, student dashboard, reports, notification emails with retry, audit trail and academy settings, login lockout that holds against
  simultaneous guesses, per-IP limits in the database, academy time zone, a production start-up guard and a deployment file set.
- Not done: a real email, a real payment gateway, a PostgreSQL run, installing the app on a phone, a real-phone check. See section 8 and `docs/launch-checklist.md`.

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

## 5b. Deployment (S2-25)
Files in the repository root: `Dockerfile` (pages and API in one image), `render.yaml` (Render: web service, PostgreSQL, two daily jobs),
`docker-compose.yml` (a server of your own, with PostgreSQL), `.env.example` (every setting, placeholders only), `scripts/docker-entrypoint.sh`.
No secret is in any of them: the host takes the values from its dashboard or from a `.env` file that git ignores. The steps, the settings,
the smoke test and what was and was not tested are in **`docs/launch-checklist.md`**. In short: nothing has been deployed, the Docker image has
not been built (no Docker here), there is no real email, no real payment and no PostgreSQL run yet.
Run the API in production mode on your own machine to see the guard work: `$env:TUTOMAX_ENV="production"; python -m uvicorn app.main:app` from
`app/backend` stops with a list of the settings that are wrong.

## 6. Project layout
```
dev.cmd, scripts/dev.ps1      one-command dev start (API + Vite; -Empty for a demo with no data), per-port pid/log in .dev/
Dockerfile, render.yaml, docker-compose.yml, .env.example, scripts/docker-entrypoint.sh   deployment (section 5b)
docs/api-contract.md          the API contract and its changelog
app/backend/app/
  core/ db/ models/ auth/ deps.py     config, database, models, login/logout/me, RBAC (Abdul Rehman Javaid)
  platform/ enrollment/               Platform Admin, users and health, setup command; enrollment and transfer (Abdul Rehman Javaid)
  audit/ core/timezone.py core/static.py   audit trail and academy settings; academy "today"; serving the built pages (Abdul Rehman Javaid)
  terms/ billing/calc.py              academy terms; money, tax and invoice status (Abdul Rehman Javaid)
  invites/ otp/ password_reset/ email/ signup/   invitations, OTP, reset, email outbox, tutor sign-up (Javeria)
  teacher_api.py seed.py              tutor schedule, roster, attendance, demo data (Qurat ul Ain)
app/backend/migrations/       Alembic migrations (alembic.ini beside it)
app/backend/tests/            pytest (`python -m pytest -q`, a few minutes)
docs/sprint2-integration-notes.md   Sprint 2 prep (Javeria)
app/frontend/src/
  api/ auth/ components/ layouts/ pages/ lib/    client, auth context, design system, auth pages (Maneeha)
  teacher/ admin/                                teacher portal; Academy Admin area (Qurat ul Ain)
  platform/                                      Platform Admin area (Abdul Rehman Javaid)
  test/                                          Vitest tests
sprint/                       protocol, planning, standups, worklogs, reports (demo-checklist.md)
```

## 7. Demo script
See `sprint/reports/demo-checklist.md` (step by step, accounts, ports, what to say, what to do before and after).

## 8. Known limitations (listed at the end of Sprint 1; the last three lines updated 27 Nov)
- The login lockout and the per-IP limits are stored in the database (a restart keeps them; Day 5 and Day 8). The lockout takes its
  attempt before the password is checked, so a burst of guesses checks exactly five. Only the OTP "fake miss" counters are in memory.
  Behind the Vite proxy (or any proxy) all browsers share one IP bucket (use `dev.cmd -NoIpLimits` for rehearsals; see the launch checklist for `FORWARDED_ALLOW_IPS`).
- The login lockout is per email: someone who knows an email can lock that user for 15 minutes.
- `/api/auth/forgot-password` answers about 20 ms faster for unknown emails (timing); identical body. Sprint 2.
- No real email provider in use: `EMAIL_BACKEND` is `console` by default. For Javeria's Brevo adapter
  (`app/email/brevo.py`) set `EMAIL_BACKEND=brevo`, `BREVO_API_KEY` and `BREVO_SENDER` (a verified sender). It has only
  been tested against a mocked HTTP layer, never the real Brevo API. A failed email at invitation, code or reset is
  handled (contract 3 to 5); there is no automatic retry or delivery status yet (S2-19).
- `?today=` (demo clock) only works with `TUTOMAX_DEMO_MODE` set to exactly `1` (`true`, `yes`, `01` count as off). `dev.cmd` sets it. Never set it in production.
- Attendance: last write wins when two tabs correct the same mark; a session can be marked from the day it takes place
  (date only, at the academy's time zone since Day 8). Deactivated students stay on the roster sheet (the enrollment decides).
- The dev secret key is public: set `TUTOMAX_SECRET_KEY` (the API logs a warning at start-up while it is the default).
- Not tested in a real browser or on a real phone: see the worklogs (screen reader, parallel submits, Ctrl+C in dev.cmd).
- SQLite is the only database that has been run; PostgreSQL support is generated and compiled but not run (`docs/launch-checklist.md` section 6).
