# Tutomax launch checklist (S2-25 reduced to a checklist, written by Abdul Rehman Javaid, Sprint 2 Day 7)

Nobody has deployed Tutomax. This is the list a person follows on the day there is a server, and it says what was and
was not tested. Items marked **(owner)** need something only the owner can give. Where a setting is named, it is read
from the environment by `app/backend/app/core/config.py` unless another file is named.

## 0. What must exist first (owner)
- [ ] A host that can run Python 3.13 and serve static files, with a domain and an HTTPS certificate (NFR-3). **(owner)**
- [ ] A PostgreSQL server and its address, `postgresql://user:password@host:5432/name`. **(owner)** Tutomax has only ever
  run on SQLite. The migrations and the whole test suite have never run on PostgreSQL (S2-16 is Blocked). Do the
  PostgreSQL test run (section 2, last item) before the first real user.
- [ ] A Brevo account and one verified sender address. **(owner)** Until then no real email is sent (S2-20 is Blocked).
- [ ] A person who is allowed to be the first Platform Admin (an email address and a strong password).

## 1. Settings (set as environment variables on the server, never in a file in the repository)
| Setting | Value in production | Why |
|---|---|---|
| `TUTOMAX_DATABASE_URL` | the PostgreSQL address | default is a SQLite file |
| `TUTOMAX_SECRET_KEY` | a long random value, 64 or more characters, kept secret | signs every session; the default is public and the API logs a warning while it is used |
| `TUTOMAX_COOKIE_SECURE` | `1` | the session cookie is sent only over HTTPS |
| `TUTOMAX_FRONTEND_URL` | `https://your-domain` (no trailing slash) | the links in emails (invite, reset, reminder) |
| `EMAIL_BACKEND` | `brevo` | default `console` writes emails to files and sends nothing |
| `BREVO_API_KEY`, `BREVO_SENDER` | the key and the verified sender | the adapter has only run against a mocked server |
| `TUTOMAX_DEMO_MODE` | not set (or `0`) | `1` lets a request choose "today" for attendance; never in production |
| `TUTOMAX_DISABLE_IP_LIMITS` | not set | `1` switches off the per-IP limits (tests only) |
| `TUTOMAX_IDLE_MINUTES` | optional, default 30 | session inactivity limit (NFR-13) |
| `TUTOMAX_PAYMENT_GATEWAY` | see below | default `fake` |

- **Payments:** the only gateway is the FakeGateway: any signed-in student or parent can "pay" with a test card and the
  invoice becomes paid. **Do not launch with it open to real users.** There is no Paddle adapter (no keys, **owner**).
  Options for a first launch: tell the academies that payment is not yet live and mark invoices by hand outside the app,
  or write the adapter first. Any other `TUTOMAX_PAYMENT_GATEWAY` value makes the pay routes answer 503.
  If the FakeGateway is used for a demo, set `TUTOMAX_FAKE_GATEWAY_SECRET` or accept that its webhook secret changes at
  every restart.
- `TUTOMAX_SEED_PASSWORD`, `TUTOMAX_DEMO_TODAY` and `python -m app.seed` are for development. Never run the seed on a
  production database: it creates accounts with a known password.

## 2. First deployment, in this order
- [ ] Copy the code to the server; `pip install -r app/backend/requirements.txt`.
- [ ] Set the settings of section 1.
- [ ] From `app/backend`: `python -m alembic upgrade head` (head is `0005` today). Then `python -m alembic check`: it must
  say "No new upgrade operations detected". The app creates tables by itself only on SQLite (dev and tests); on any other database the migrations are the only way tables appear.
- [ ] Create the first Platform Admin: set `TUTOMAX_PLATFORM_ADMIN_PASSWORD`, then
  `python -m app.platform.create_admin --email <address> --name "<name>"`. Remove the password variable afterwards.
- [ ] Start the API: `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` under a service manager that restarts
  it (one process: the per-IP limits for OTP, resend and sign-up are kept in the process, so with several processes each
  has its own count; the login lockout is in the database and is shared).
- [ ] Build the pages: from `app/frontend` run `npm ci` and `npm run build`; serve the `dist` folder.
- [ ] Put a reverse proxy in front on the domain: HTTPS; static files from `dist` (any unknown path answers
  `index.html`, the pages use client-side routes); every path starting with `/api` goes to the API on port 8000. The pages
  call `/api` on their own address, so the browser sees one origin. Redirect plain HTTP to HTTPS.
- [ ] Schedule invoice generation **daily** (decision of the Product Owner, Day 5): `python -m app.billing.generate` from
  `app/backend` with the same settings. It is safe to run twice. A run issues invoices only for the period that contains
  that day; if it did not run for a while use `--date YYYY-MM-DD` for a day inside each missed period, and know that the
  due date is then counted from that date (14 days).
- [ ] Back up the database daily (PostgreSQL `pg_dump`) and test one restore. Grades, attendance history and payments
  are append-only records: a restore must not lose rows.
- [ ] Run the PostgreSQL test run once, on a separate empty database whose name contains "test" (the tests drop its
  tables): `TUTOMAX_TEST_DATABASE_URL=postgresql://.../tutomax_test python -m pytest -q` from `app/backend`. **Not done yet.**

## 3. Smoke test after every deployment (10 minutes, by hand)
- [ ] `GET /api/health` answers `{"status": "ok"}`, and the page loads over HTTPS with no browser warning.
- [ ] Log in as the Platform Admin, create a test academy with a made-up admin address you control. An email arrives from
  the verified sender (this is the first real email ever sent: check spam, check the link goes to your domain).
- [ ] Accept the invitation, enter the code from the email, land on the empty dashboard.
- [ ] Add a class, invite a student into it, accept, see the enrollment. Add a fee, run the generation command, see the
  invoice in the list. Press "Resend reminder": the email arrives.
- [ ] Forgot password for the test admin: a reset email arrives and the link works once.
- [ ] Log in five times with a wrong password: the sixth try says "Too many attempts". Restart the API: still locked.
- [ ] Suspend and reactivate the test academy from the Platform Admin screen; its admin is refused while suspended.
- [ ] Delete nothing by hand in the database. Deactivate the test academy's users and keep the academy as a test record,
  or ask for a clean database before the real launch.

## 4. Known limits to say out loud at launch
- Real email: never tested against Brevo. Real payment: none. PostgreSQL: never run. A real phone: never tested.
- The per-IP limits (sign-up, OTP, resend) are in process memory: a restart clears them.
- Two requests at the same instant: terms can overlap, a fee name check and two same-instant enrollments can pass
  together on SQLite; PostgreSQL has locks for terms but the rest was never run there.
- Generation is a command, not a service: nobody is told if the schedule stops. Check the invoice list once a week.
- The reminder has no history and no retry (S2-19 reduced). Notifications by a second channel do not exist.
- No audit trail of who changed what outside the grade and attendance histories (S2-21 cut). No Platform Admin user
  list or health view (S2-22 cut). No installable app mode (S2-13 cut). No parent dashboard (S2-17 cut).
- A deactivated student cannot be reactivated and a class cannot be reactivated; there is no screen to deactivate a
  student.

## 5. Rolling back
- Code: deploy the previous version, keep the database. If the new version ran a migration, run
  `python -m alembic downgrade <previous revision>` first (every migration here has a working downgrade, checked on
  SQLite), then deploy the old code.
- Data: restore the last backup only when rows were damaged; a restore loses everything after the backup.
