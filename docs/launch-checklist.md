# Tutomax launch checklist (S2-25 and S2-16 documents, Abdul Rehman Javaid, Sprint 2 Day 8)

Nobody has deployed Tutomax yet. This is the list a person follows on the day there is a server, and it says what was
tested and what was not. Items marked **(owner)** need something only the owner can give. Where a setting is named, it is
read from the environment by `app/backend/app/core/config.py` unless another file is named.
Database version today: **migration head `0011`** (one head, `python -m alembic check` says "No new upgrade operations detected").

## 0. What Tutomax is today (so the launch says no more than is true)
Built and run by the team on SQLite with the console email backend: login for the five roles, tutor sign-up with an academy
code and approval, invitations, OTP and password reset, classes, terms, enrollment and transfer, attendance, grades, fee
structures, invoices and their generation, test-mode payments (fake gateway only), parent links and dashboard, student
dashboard, reports with CSV, notification emails with retry, the audit trail of fee and academy-setting changes, the Platform
Admin area (academies, **users across academies, system health**), login lockout stored in the database and safe against
simultaneous guesses, per-IP limits stored in the database, academy time zone.
**Not done, and not to be claimed:** a real email (Brevo never called), a real payment (no Paddle adapter), PostgreSQL (never
run on a server, see section 6), a real phone, installable app mode, a screen reader.

## 1. What must exist first (owner)
- [ ] A host that runs Docker images (Render is prepared in `render.yaml`) or Python 3.13 plus a static file server, with a
  domain or the host's own address and an HTTPS certificate (NFR-3). **(owner)** Render and similar hosts give HTTPS by themselves.
- [ ] A PostgreSQL server and its address, `postgresql://user:password@host:5432/name` (Render's database in `render.yaml` gives one). **(owner)**
- [ ] A Brevo account and one verified sender address. **(owner)** Until then no real email is sent (S2-20 is Blocked).
- [ ] A person who is allowed to be the first Platform Admin: an email address and a strong password.
- [ ] A decision about payments: only the fake gateway exists (section 2).

## 2. Settings (environment variables on the host, never in a file in the repository)
`.env.example` lists every one with a placeholder. `render.yaml` and `docker-compose.yml` read them; neither contains a value that is a secret.
| Setting | Production value | Why |
|---|---|---|
| `TUTOMAX_ENV` | `production` | **the start-up guard**: the API refuses to start (and says which line) unless the four next lines are right |
| `TUTOMAX_SECRET_KEY` | a long random value, 64 characters or more, secret | signs every session; at least 32 and not the public development key |
| `TUTOMAX_COOKIE_SECURE` | `1` | the session cookie is sent only over HTTPS |
| `TUTOMAX_FRONTEND_URL` | `https://your-domain` (no trailing slash) | the links in emails; must start with `https://` |
| `TUTOMAX_DEMO_MODE` | not set | `1` lets a request choose "today"; refused in production |
| `TUTOMAX_DISABLE_IP_LIMITS` | not set | refused in production |
| `TUTOMAX_DATABASE_URL` | the PostgreSQL address | default is a SQLite file; the app only warns if it is still SQLite |
| `EMAIL_BACKEND` | `brevo` (`console` until the account exists) | `console` writes emails to files and sends nothing; the API warns at start-up |
| `BREVO_API_KEY`, `BREVO_SENDER` | the key and the verified sender | the adapter has only run against a mocked server |
| `TUTOMAX_PAYMENT_GATEWAY` | `fake` (warned) | the only gateway today; any other value makes the pay routes answer 503 |
| `TUTOMAX_STATIC_DIR` | set by the Dockerfile (`/app/pages`) | the API serves the built pages itself |
| `TUTOMAX_BOOTSTRAP_ADMIN_EMAIL`, `TUTOMAX_BOOTSTRAP_ADMIN_NAME`, `TUTOMAX_PLATFORM_ADMIN_PASSWORD` | the first Platform Admin | made once at start when none exists (container start); **remove the password afterwards** |
| `FORWARDED_ALLOW_IPS` | see "behind a proxy" below | which proxy addresses may set the visitor's address |
| `TUTOMAX_IDLE_MINUTES` | optional, default 30 | session inactivity limit (NFR-13); each academy can set its own in "Settings & Audit Trail" |
| `TUTOMAX_FAKE_GATEWAY_SECRET` | optional | the fake gateway's webhook secret, otherwise it changes at every restart |

- **Payments:** the only gateway is the FakeGateway: any signed-in student or parent can "pay" with a test card and the invoice becomes
  paid. **Do not open it to real users.** There is no Paddle adapter (no keys, **owner**). For a first launch: tell the academies that
  payment is not live and mark invoices by hand outside the app, or write the adapter first.
- **Behind a proxy:** the per-IP limits (sign-up, OTP, resend, forgot password) use the address the server sees. Behind Render's or any
  proxy that is the proxy's address, so all visitors would share one bucket (10 sign-ups per hour for everybody). `FORWARDED_ALLOW_IPS`
  decides whose `X-Forwarded-For` is believed (uvicorn reads it). `*` believes everybody, which lets a visitor invent an address and
  skip the limit. The files ship with `127.0.0.1` (safe, shared bucket). Set the proxy's real address once you know it.
- `TUTOMAX_SEED_PASSWORD`, `TUTOMAX_DEMO_TODAY` and `python -m app.seed` are for development. Never run the seed on a production
  database: it creates accounts with a known password.

## 3. The deployment file set
| File | What it is | Tested |
|---|---|---|
| `Dockerfile` | builds the pages (Node 24), then a Python 3.13 image with the API serving them; one process; runs as a non-root user | **not built**: no Docker on the team's machine. Its steps (`npm ci`, `npm run build`, `alembic upgrade head`, uvicorn, `TUTOMAX_STATIC_DIR`) were each run by hand or in a test |
| `scripts/docker-entrypoint.sh` | start: migrate, make the first Platform Admin if asked and none exists, run the API; with an argument it runs that command (the daily jobs) | the admin step by `tests/test_deployment.py`; the script itself not run |
| `render.yaml` | Render Blueprint: web service, PostgreSQL, two daily cron jobs (02:00 and 02:30 UTC); secrets typed in the dashboard (`sync: false`) | parsed and checked by a test (keys, no secret value); never given to Render |
| `docker-compose.yml` | the same with its own PostgreSQL for a server you run yourself; refuses to start without `POSTGRES_PASSWORD`, `TUTOMAX_SECRET_KEY`, `TUTOMAX_FRONTEND_URL` | checked by a test; never run |
| `.env.example`, `.dockerignore` | placeholders only; the context excludes databases, outbox, `.env`, `sprint/`, images | read |
`.gitignore` already refuses `.env` and `.env.*` (not `.env.example`). Pattern scan of the new files for keys and tokens: none (a test does it).

## 4. First deployment, in this order
**Render:** New > Blueprint, pick the repository, fill in the `sync: false` values (`TUTOMAX_FRONTEND_URL` is the service's address,
`TUTOMAX_BOOTSTRAP_ADMIN_EMAIL`, `TUTOMAX_PLATFORM_ADMIN_PASSWORD`, optionally Brevo), deploy. Afterwards delete the password variable.
**Docker host:** copy `.env.example` to `.env`, fill it in, `docker compose up -d --build`, put a reverse proxy with HTTPS in front of
`127.0.0.1:8000`, schedule the two daily commands (see the end of `docker-compose.yml`).
**By hand (no Docker):**
- [ ] Copy the code; `pip install -r app/backend/requirements.txt`; set the settings of section 2.
- [ ] From `app/backend`: `python -m alembic upgrade head`. Then `python -m alembic check`: "No new upgrade operations detected". On any
  database except SQLite the migrations are the only way tables appear (the app refuses to start on a missing table and says so).
- [ ] The first Platform Admin: set `TUTOMAX_PLATFORM_ADMIN_PASSWORD`, run `python -m app.platform.create_admin --email <address> --name "<name>"`
  (add `--if-none` in a start-up script: it then does nothing when one exists). Remove the password variable afterwards.
- [ ] Build the pages: from `app/frontend` run `npm ci` and `npm run build`; set `TUTOMAX_STATIC_DIR` to the `dist` folder (or serve it from a proxy).
- [ ] Start ONE API process: `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --proxy-headers` under a service manager that restarts it.
- [ ] Reverse proxy: HTTPS, everything to the API (it serves the pages and `/api`), HTTP redirected to HTTPS.
**Always:**
- [ ] Schedule invoice generation and notifications **daily** (Product Owner, Day 5): `python -m app.billing.generate` then
  `python -m app.notifications.send`, same settings. Both are safe to run twice. Without `--date` each command now uses the calendar date of each academy's own time zone (Day 8, round 2), so the hour of the run no longer matters; `--date` overrides it for every academy. A run issues invoices only for
  the period that contains that day; after a gap use `--date YYYY-MM-DD` for a day in each missed period (due date counted from it, 14 days).
- [ ] Back up the database daily (`pg_dump`) and test one restore. Grades, attendance history, payments and the audit trail are append-only: a restore must not lose rows.

## 5. Smoke test after every deployment (10 minutes, by hand)
- [ ] `GET /api/health` answers `{"status": "ok"}`, the page loads over HTTPS with no browser warning, and a deep link (`/platform`) reloads.
- [ ] Sign in as the Platform Admin. **System Health** shows "Database", "Database version" and "Secret key" as OK. "Email" and "Payments" show
  "Needs attention" until Brevo and a real gateway exist: that is expected and honest.
- [ ] Onboard a test academy with a made-up admin address you control. An email arrives from the verified sender (the first real email ever
  sent: check spam, check the link goes to your domain).
- [ ] Accept the invitation, enter the code, land on the empty dashboard. Open **Settings & Audit Trail**, change the tax rate: the history shows who and when.
- [ ] Add a class, invite a student, accept, see the enrollment. Add a fee, run the generation command, see the invoice. "Resend reminder": the email arrives.
- [ ] Forgot password for the test admin: a reset email arrives and the link works once.
- [ ] Five wrong passwords: the sixth try says "Too many attempts". Restart the API: still locked.
- [ ] Suspend and reactivate the test academy from the Platform Admin screen; its admin is refused while suspended. **Users** lists both accounts.
- [ ] Delete nothing by hand in the database. Deactivate the test academy's users and keep the academy as a test record, or ask for a clean database before the real launch.

## 6. S2-16: what is proved about PostgreSQL, and what needs a server
No PostgreSQL server exists on the team's machine, so nothing has run on one. What was done instead:
**Verified here (tests `test_postgres_offline.py`, `test_migrations.py`, run on SQLite and offline):**
- Every migration, `0001` to `0011`, produces SQL for the `postgresql` dialect with `alembic upgrade head --sql`: one by one (`base:0001`, `0001:0002`, and so on),
  all together, and every downgrade (`head:base --sql`).
- The tables, columns, types, NOT NULL flags and indexes in that SQL are exactly those of the models compiled for PostgreSQL (a test compares them; adding a column to a
  model without a migration fails it, shown by mutation).
- No SQLite-only text in the generated SQL; boolean defaults are PostgreSQL-safe; the append-only trigger of `audit_log` has its PostgreSQL form (function, update, delete, truncate).
- One Alembic head; a database built by the migrations alone equals one built from the models (SQLite).
- Queries: every statement the code sends in a long list of test files was compiled for PostgreSQL (`tests/pg_compile_plugin.py`, report in the Day 8 worklog): no failure.
  The few raw `text()` statements are listed and a test fails when a new one appears, so a person must read it for PostgreSQL.
  Reviewed by reading: all `GROUP BY` queries select only grouped columns or aggregates (PostgreSQL is strict, SQLite is not); no `strftime`, `rowid`, `INSERT OR`, `GLOB`;
  money is `Numeric` and added in Python; `with_for_update` is used where a lock is meant (terms, join requests) and is ignored by SQLite.
- The login lockout's atomic step has a PostgreSQL branch (advisory lock per address).
**NOT verified, needs a real server (do these before the first real user):**
- That PostgreSQL accepts the generated SQL (`CREATE FUNCTION ... $$`, partial unique index, check constraints named like their enum) and that `upgrade head` then `downgrade base` run clean.
- The whole test suite on PostgreSQL: create an empty database whose name contains "test" and run `TUTOMAX_TEST_DATABASE_URL=postgresql://.../tutomax_test python -m pytest -q` from `app/backend`
  (the tests drop its tables). Expect to look at: tests that rely on SQLite's loose typing or id reuse, ordering of rows without ORDER BY, and the lockout burst test (it uses a SQLite file).
- Concurrency on PostgreSQL: the lockout burst, two enrollments at once, terms overlap, payment attempts (the code has locks and unique indexes for them; only SQLite has run).
- Timestamps with time zone and the audit trigger behaving as intended, and `alembic check` on a PostgreSQL database.

## 7. Known limits to say out loud at launch
- Real email: never tested against Brevo. Real payment: none. PostgreSQL: never run. A real phone: never tested. The Docker image: never built.
- Per-IP limits behind a proxy: see section 2 (shared bucket unless the proxy address is configured).
- The academy time zone moves "today" in the admin, billing, payment, student, parent, terms, report, tutor and grade routes. Since Day 8 round 2 the invoice generation and notification commands follow it too (without `--date`). Not yet: the "today" inside the invitation and class-schedule services.
- Two windows on one attendance sheet: the page now sends the mark it loaded and the API refuses a save that would overwrite a different mark it never saw (409 `attendance_changed`, "Reload the page"). Older clients that send no such value still get last write wins. Deactivated students (switched off without the "leave" screen) can still appear on a roster sheet while their enrollment is open; the "leave" action ends the enrollments.
- The API answers HEAD on `/api/health` and the built pages, for uptime monitors.
- `dev.cmd -Empty`: the hidden password prompt (`Read-Host -AsSecureString`) was NOT exercised; it waits for a real console and cannot run from a tool. The environment-variable path was run.
- The login lockout is per address: someone who knows an address can lock that person for 15 minutes (accepted). It is now safe against a burst: exactly five guesses are
  checked however many arrive at once. The price: a correct password sent at the same instant as five wrong guesses is also refused until the lock ends.
- Two requests at the same instant: a fee name check and two same-instant enrollments can pass together on SQLite; PostgreSQL has locks for terms but the rest was never run there.
- Generation is a command, not a service: nobody is told if the schedule stops. Check the invoice list once a week (System Health shows failed emails and unpaid invoices).
- The audit trail covers fee structures and academy settings (and suspension). It does not cover classes, enrollment, users or invoices; grades and attendance have their own histories.
  The Platform Admin has no platform-wide audit view (each academy sees its own).
- The installable app mode (S2-13) exists: manifest, icons, service worker (shell only, `/api` never cached). It needs HTTPS (or localhost) to install; not tried on a real phone. A deactivated student cannot be reactivated and a class cannot be reactivated.

## 8. Rolling back
- Code: deploy the previous version, keep the database. If the new version ran a migration, run `python -m alembic downgrade <previous revision>` first (every migration here has a
  working downgrade, checked on SQLite and generated for PostgreSQL), then deploy the old code. Downgrading `0009` drops the audit trail: take a backup first.
- Data: restore the last backup only when rows were damaged; a restore loses everything after the backup.
