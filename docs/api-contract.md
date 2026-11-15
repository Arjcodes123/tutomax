# Tutomax API contract (Sprint 1) - v0.6

Owner: ARJ. Status: **v0.6, Day 7 (Wed 11 Nov 2026): all sections implemented and tested; the changelog at the end lists every change**. Shapes below are what we build to. If something has to change,
ARJ edits this file and announces it in the daily scrum. Sections owned by others are marked (Javeria) / (Quratulayn).

## 1. Conventions

- Base path `/api`. Dev: the Vite proxy forwards `/api` to `http://localhost:8000`, so the browser always calls `/api/...`.
- JSON in, JSON out. Field names are `snake_case`. Timestamps are ISO 8601 UTC, e.g. `2026-11-03T09:30:00Z`.
- **Auth = HttpOnly cookie** `tutomax_session` (JWT). React never sees the token. The API client must send
  `credentials: "include"` (fetch) or `withCredentials: true`. No `Authorization` header, nothing in localStorage.
- Cookie flags: `HttpOnly`, `SameSite=Lax`, `Path=/`, `Secure` only when `TUTOMAX_COOKIE_SECURE=1` (production, HTTPS).
- **Inactivity timeout (NFR-13):** every authenticated request refreshes the cookie. If the user is idle longer than the
  configured period (default 30 min), the next request returns `401` with code `session_expired`.
- Ids are integers (autoincrement). Declarative `Base` is `app.db.base.Base`.
- Roles (string values): `academy_admin`, `tutor`, `parent`, `student`, `platform_admin`.
- Emails are compared case-insensitively and stored lowercase.
- There is **no public registration endpoint** (FR-1.3). Accounts come only from invitations.

### Error format (every non-2xx response)

```json
{ "error": { "code": "invalid_credentials", "message": "Incorrect email or password. Please try again." } }
```

`message` is safe to show to the user. Branch on `code`, never on `message`. Validation errors (HTTP 422) use code
`validation_error` and add `"fields": { "password": "Must be at least 8 characters." }`.

| HTTP | code | Meaning / where the UI goes |
|---|---|---|
| 401 | `invalid_credentials` | Screen 02 (message above, exact wireframe text) |
| 401 | `not_authenticated` | No cookie. Go to `/login` |
| 401 | `session_expired` | Screen 07, `/session-expired` |
| 403 | `forbidden` | Screen 08, `/403` (wrong role, or another tutor's record inside the SAME academy) |
| 403 | `email_not_verified` | Login ok but OTP step still needed (see 2.1) |
| 403 | `account_disabled` | Account deactivated |
| 404 | `not_found` | Record does not exist, **or belongs to another academy** (we never reveal other tenants' data) |
| 410 | `invalid_link` | Invite/reset link expired or already used. Screen 06 / reset expired state |
| 422 | `validation_error` | Field errors |
| 429 | `rate_limited` | Too many tries (login, OTP, resend). Has `retry_after_seconds` |

## 2. Auth (ARJ) - screens 01, 02, 07, 08

### 2.1 `POST /api/auth/login`
Request:
```json
{ "email": "tutor@horizon.test", "password": "••••••••" }
```
200 (sets cookie `tutomax_session`):
```json
{ "user": { "id": 7, "email": "tutor@horizon.test", "full_name": "Sana Khan", "role": "tutor",
            "academy_id": 1, "academy_name": "Horizon Tutoring Academy", "email_verified": true },
  "redirect_to": "/teacher/dashboard" }
```
`redirect_to` by role: `academy_admin` -> `/admin/dashboard`, `tutor` -> `/teacher/dashboard`,
`parent` and `student` -> `/home`, `platform_admin` -> `/platform`. (Sprint 1 only builds the tutor page; the others can
show a placeholder.)

Errors: 422 `validation_error` (bad email format, empty password, `fields` per input), 401 `invalid_credentials` (same response for unknown email and wrong password, so we do not leak which accounts
exist), 403 `account_disabled`, 429 `rate_limited` (5 failed attempts for the same email within 15 minutes lock login for 15 minutes; body has
`retry_after_seconds`, also a `Retry-After` header; a successful login clears the counter).
Known trade-off (Sprint 1): the lockout is per email, in memory, so someone who knows an email can lock that user out for 15 minutes, and a server restart clears it. Accepted for now; a per-IP limit is a later story.
An invited user who has set a password but not yet entered the OTP gets 403 `email_not_verified`; the frontend sends them
to the OTP page (no cookie is set in that case). The error body also carries `"email"` so the page can prefill it.
Login emails are trimmed and lowercased by the server.

### 2.2 `POST /api/auth/logout`
No body. Always 204 and clears the cookie (even if the session was already expired). Every portal needs a logout button.

### 2.3 `GET /api/auth/me`
200: same `user` object as in login (no `redirect_to`), plus `"idle_timeout_minutes": 30` so the UI can warn before
expiry. The body is the user object directly, NOT wrapped in `{user: ...}` (confirmed for Maneeha).
401 `not_authenticated` / `session_expired` / `session_revoked` (password was changed after this cookie was issued, see 2.6); 403 `account_disabled` if the account was deactivated mid-session. Frontend calls this on app start to learn whether it is logged in.

### 2.4 Role guard (backend only, for information)
Dependencies `get_current_user` and `require_roles(Role.TUTOR, ...)`. Wrong role -> 403 `forbidden`. Academy scoping is
always taken from the logged-in user's `academy_id`, never from a request parameter.

Import them from `app.deps`: `get_db`, `get_current_user` (returns the SQLAlchemy `User`, so `user.id`, `user.academy_id`,
`user.role` is a `Role` enum), `require_roles(Role.TUTOR, ...)`. Raise errors with `from app.core.errors import ApiError`:
`raise ApiError(404, "not_found", "Session not found")` (extra keyword arguments are added to the error body).
Rule for record lookups: filter by `academy_id` first (not found -> 404), then check ownership (someone else's record in
my academy -> 403 `forbidden`).

### 2.5 Session cookie details
- Name `tutomax_session`, value is a signed JWT (HS256) with claims `sub` (user id), `iat` (login time), `last` (last
  activity), `pwd` (password-change stamp, 2.6) and `exp` (hard cap 12 h after login).
- Sliding idle timeout: each authenticated request re-sets the cookie with a new `last`. If `now - last` is more than the
  idle limit, the answer is 401 `session_expired`. The limit is the academy's `SessionSetting` row, else the platform row
  (`academy_id` NULL), else 30 minutes. The browser cookie itself lives for the 12 h cap, so the frontend sees
  `session_expired` and not `not_authenticated` after idling.
- Passwords: argon2id. Rule (proposed in open question 1, implemented in `app.core.security.password_problem`): 8 to 128 chars,
  at least one letter and one digit.

### 2.6 Session revocation after a password change (v0.4, decided Day 4, S1-16)
- Column `users.password_changed_at` (nullable, UTC). Javeria's reset service sets it to `now` in the SAME transaction
  that stores the new hash (`user.password_changed_at = datetime.now(timezone.utc)`). First-time activation (invite
  accept) does NOT set it.
- Every session cookie carries a claim `pwd` = epoch seconds of `password_changed_at` (0 if never). `get_current_user`
  compares it with the user's current value on every request: different means 401 `session_revoked`, message "Your
  password was changed. Please log in again." Sliding refresh copies the current value, so a live session is not hurt.
- A fresh login after the reset carries the new value and works. Every other device is logged out at its next request.
- Anyone who issues a cookie must use `session_token_for(user)` (`app.core.security`), not `create_session_token(user.id)`:
  the old form writes `pwd=0`, which fails closed (the user simply has to log in once more). Login, refresh and
  `app/otp/router.py` (OTP verify, changed Day 5) all use it. Implemented Day 5: `reset_password` sets
  `password_changed_at` in the same commit as the hash (a 422 or 410 does not touch it).
- Frontend: `session_revoked` is handled like `not_authenticated` (goes to `/login`); a message on the login page is optional.
- Not done: revocation on logout-everywhere, deactivation (already handled by `is_active`), role change. Later.

## 3. Invitations (Javeria) - screens 05, 06

### 3.1 `POST /api/invitations` (academy_admin only)
```json
{ "email": "new.tutor@horizon.test", "full_name": "Ayesha Malik", "role": "tutor" }
```
201: `{ "id": 12, "email": "...", "role": "tutor", "expires_at": "2026-11-10T09:30:00Z" }`. Role is one of `tutor`, `parent`,
`student` (anything else, including `academy_admin` and `platform_admin`: 422 on `role`, "Role must be tutor, parent or student."; a missing `role` gives the raw text "Field required"). `full_name` is trimmed, empty or blank is 422 "Name is required.", longer than 200 characters is silently cut to 200. The email is trimmed and lowercased (a differently cased address of an existing account is 409 too). Link valid 7 days. Email already registered (in any academy): 409 `email_exists` with the generic message "This email cannot be invited. Check the address or contact support." (PO decision Day 5, Quratulayn: the text does not say where the account lives; trade-off: one bit of leak behind an admin login, because `users.email` is globally unique and a silent "free" answer would create an invite that dies at accept; real fix, one person in two academies, is a Sprint 2 data-model story). Inviting the same
email again cancels the older link (works as "resend"). Non-admin (tutor, parent, student and **platform_admin**): 403 `forbidden`; no session: 401 `not_authenticated`. There is no way to invite or create a platform admin in Sprint 1 (they exist only through the seed; FR-1.7 platform tooling is Sprint 2). A body that is not JSON gives 422 with the field name "0" (framework text, cosmetic). The academy comes from the admin's account (FR-1.4). The email contains
`/invite/accept?token=<token>`; in dev read it from `app/backend/outbox/*.json`.

### 3.2 `GET /api/invitations/{token}`
Used to fill screen 05 before the form is submitted.
200: `{ "full_name": "Ayesha Malik", "email": "...", "role": "tutor", "academy_name": "Horizon Tutoring Academy",
"invited_by_name": "Sana Khan" }`. 410 `invalid_link` -> screen 06 ("This link has expired or was already used.").

### 3.3 `POST /api/invitations/{token}/accept`
```json
{ "password": "...", "confirm_password": "..." }
```
201: `{ "email": "...", "otp_required": true }`. The OTP email is sent now. No cookie yet. Errors: 410 `invalid_link`,
422 `validation_error` (min 8 characters, passwords must match).

## 4. OTP email verification (Javeria) - screen 05 step 2

- `POST /api/otp/verify` body `{ "email": "...", "code": "123456" }` -> 200 `{ "verified": true }` and the session cookie
  is set, response also has `user` and `redirect_to` as in login. Errors: 422 `otp_invalid` (with `attempts_left`),
  429 `rate_limited`. **Day 4 (S1-16):** `otp_expired` (410) is no longer returned: an expired code, no live code, an
  unknown, verified or deactivated account all answer 422 `otp_invalid` exactly like a wrong guess (attempts_left counts
  down 4..0, then 429 after 5 misses, also for unknown emails), so nothing reveals that an account exists. The UI shows
  "not correct or expired, request a new one" and keeps Resend visible.
- `POST /api/otp/resend` body `{ "email": "..." }` -> always 202 `{ "resend_available_in_seconds": 60 }`. **Day 4
  (S1-16, ARJ decision):** the per-ACCOUNT checks no longer answer 429; inside the 60 s cooldown or over 5 codes per hour the answer is the same 202
  and nothing is sent. The only 429 resend can return is the per-IP limit below. The body always says 60 (the real wait is not exposed).
- Codes are 6 digits, valid 10 minutes (confirmed, S1-06). 5 wrong guesses lock the code: 429 `rate_limited`, user must
  resend. Resend: 60 s cooldown, max 5 codes per hour. A new code cancels the previous one.
- `otp_invalid` and `otp_expired` use the standard error format (`attempts_left` is a sibling of `message`). Unknown or
  already-verified emails get `otp_invalid` on verify and a silent 202 on resend (no account enumeration).
- Verify sets the same `tutomax_session` cookie as login.
- **Per-IP limits (Day 5, S1-16):** `POST /api/otp/verify` 20 requests per 10 minutes per IP, `POST /api/otp/resend`
  10 per hour per IP. Over the limit: 429 `rate_limited` with `Retry-After` and `retry_after_seconds`, message "Too many
  requests from this device. Please try again later." This also applies to `resend` (which otherwise never returns 429).
  The count ignores whether the email exists, so it leaks nothing. The UI shows the message plus the wait ("Try again in about 7 minutes" / "in 57 minutes", from `retry_after_seconds`) and keeps the Resend button visible. Verified in Chrome on Day 9 for forgot ("Too many requests. Try again in 60 minutes."), verify and resend.
  The IP is the socket address (X-Forwarded-For is not trusted); behind the Vite proxy everyone shares one IP.
  In memory, per process, cleared on restart. `TUTOMAX_DISABLE_IP_LIMITS=1` switches them off (browser test runs).
- Known limitation (Sprint 1): the per-account limits remain, so someone who knows an email can still use up that
  user's 5 guesses or 5 sends per hour from a normal IP (denial of service for one address). Accepted, same as login.
- The verify cookie is built with `session_token_for(user)` (carries the `pwd` claim, contract 2.6), so a user who
  reset their password before verifying the OTP is not logged out right after verifying.

## 5. Forgot / reset password (Javeria) - screens 03, 04

- `POST /api/auth/forgot-password` body `{ "email": "..." }` -> always 202 `{ "message": "Reset link emailed" }`, whether
  or not the email exists (no account enumeration). Wireframe text: "Reset link emailed".
- `GET /api/auth/reset-password/{token}` -> 200 `{ "valid": true }` or 410 `invalid_link` (expired after 24 hours or used).
- `POST /api/auth/reset-password` body `{ "token": "...", "password": "...", "confirm_password": "..." }` -> 200
  `{ "message": "Password updated" }`. 410 `invalid_link`, 422 `validation_error`. A token works once only.
- Implemented in `app/password_reset/` (Day 3). Link in the email: `{TUTOMAX_FRONTEND_URL}/reset-password?token=...`, valid 24 h.
  A new request cancels older links; a successful reset cancels all open links of that user. A 422 (weak password or
  mismatch) does NOT burn the link, an unknown or used or expired token is 410 even if the password is also wrong.
  Forgot is silently limited to 3 links per hour per account (still 202, no 429, so existence is not leaked).
  Disabled accounts get 202 but no email.
- **Day 5 (S1-16):** a successful `POST /api/auth/reset-password` sets `users.password_changed_at`, so every session
  cookie issued before it answers 401 `session_revoked` (contract 2.6). The caller of reset has no cookie (200 only
  `{ "message": "Password updated" }`), the user logs in again with the new password.
- **Per-IP limit (Day 5):** `POST /api/auth/forgot-password` accepts 10 requests per hour per IP, then 429
  `rate_limited` (with `Retry-After`). The limit counts every request, known email or not, so it leaks nothing. This is
  the only 429 forgot-password can return. Reset itself has no IP limit (256-bit tokens).

## 6. Tutor API (Quratulayn) - screens 33, 34, 41 - v0.2 (Day 2, implemented in `app/teacher_api.py`)

All require role `tutor` and are filtered by the tutor's own `id` and `academy_id` (never a request parameter).
Dates are `YYYY-MM-DD`, times are local `HH:MM` (academy wall-clock, no timezone in Sprint 1).

- `GET /api/tutor/schedule?week_start=2026-11-02` (any day of the week works, default = this week; weeks run Mon-Sun)
  -> `{ "week_start", "week_end", "tutor": {"id","name"}, "sessions": [ { "id", "class_id", "class_name": "Math 101",
  "subject": "Mathematics", "date", "start_time", "end_time", "room", "status": "scheduled|cancelled",
  "student_count" } ] }` sorted by date then time. Bad date -> 422 `validation_error`.
- `GET /api/tutor/sessions/{id}` -> the session fields above (no student_count) plus `"roster": [ { "enrollment_id",
  "student_id", "name", "enrollment_status": "Active|Ended|Upcoming", "start_date", "end_date" } ]`, alphabetical.
  Status is relative to the session date (FR-2.5).
- `GET /api/tutor/dashboard` -> `{ "date", "tutor_name", "sessions_today", "sessions_this_week", "active_classes",
  "active_students", "next_session": { "id", "class_name", "date", "start_time", "room" } | null }`.
- Edge cases (v0.3, Day 3): a `cancelled` session stays in the schedule and opens in detail, but is not counted in
  `sessions_today` / `sessions_this_week` and is never `next_session`. Sessions of an **inactive class** are hidden from
  the schedule and the counts; its detail still opens and carries `"class_active": false`. An idle-expired cookie gives
  401 `session_expired` on all three routes, a deactivated tutor 403 `account_disabled`.
- Errors: wrong role -> 403 `forbidden`. Session of **another tutor in the same academy** -> 403 `forbidden` (Access
  Denied screen 08). Session of **another academy** or non-existent id -> 404 `not_found` (existence not leaked).
  Changes from v0.1: field names follow the frontend mocks (`date`, `start_time`, `end_time`, `name`) instead of
  `starts_at`/`full_name`; dashboard keys renamed.

- **v0.5 (Day 5, Quratulayn):** `week_start` and `today` must be between 2000-01-01 and 2100-12-31, `{id}` between 1 and
  2147483647, otherwise 422 `validation_error` (they were 500s). `today` on `/dashboard` (and on the attendance PUT) is a
  documented demo/test parameter; the teacher page accepts `/teacher/dashboard?today=YYYY-MM-DD` and passes it on.
  The session roster only lists students of the tutor's own academy.
- **Attendance (S1-17, backend done Day 5)**, tutor only, same ownership rule as the detail (other tutor 403, other
  academy or missing 404):
  - `GET /api/tutor/sessions/{id}/attendance` -> `{ "session_id", "class_name", "date", "start_time", "status", "class_active",
    "submitted", "present", "absent", "total", "records": [ { "student_id", "name", "status": "present|absent|null" } ] }`.
    Only students **Active on the session date** are listed, alphabetical. `submitted` = every listed student is marked.
  - `PUT /api/tutor/sessions/{id}/attendance[?today=YYYY-MM-DD]` body `{ "records": [ {"student_id", "status": "present|absent"} ] }`
    must cover every active student exactly once; returns the same shape as GET (screen 36 counts). Can be sent again to
    correct marks. Errors: 422 `incomplete` (names of unmarked students in `fields.records`), 422 `invalid_student`
    (not on the roster, another academy, not yet enrolled/ended), 422 `validation_error` (empty, duplicate, status other than
    present/absent), 409 `session_cancelled`, 409 `class_inactive`, 409 `session_in_future` (session date after `today`),
    409 `conflict` (two submissions raced).
  - `GET /api/tutor/sessions/{id}/attendance/history` -> `{ "session_id", "history": [ { "student_id", "name", "status",
    "previous_status" (null = first mark), "changed_by", "changed_at" } ] }` newest first. Every first mark and every change is
    kept (FR-3.4); an identical re-submit adds nothing.
  - New tables `attendance` and `attendance_history`: existing dev databases need `dev.cmd -Reset`.
  - UI (Day 6): `/teacher/sessions/{id}/attendance` (screens 35, 36, 37) and `/teacher/attendance` (list). The UI calls the
    attendance endpoints without the global 403 redirect, so a 403 `forbidden` is shown as screen 37 in place.
- **Demo date (Day 6):** the `?today=` parameter (dashboard, attendance PUT) is honoured ONLY when the API runs with `TUTOMAX_DEMO_MODE=1` (`dev.cmd` sets it); otherwise it is ignored and the server date counts (review fix, so a tutor cannot mark a future session). Attendance history `changed_at` now ends in `Z` (UTC); `student_id` must be a real integer. Known limits: a session can be marked from the start of its day (only the date is compared), corrections are last-write-wins, `submitted` is derived (an enrollment added later for the same date makes the sheet "not submitted" again), a deactivated student stays on the sheet while the enrollment is active. `python -m app.seed [YYYY-MM-DD]` or env `TUTOMAX_DEMO_TODAY` builds the sessions around that day (a
  weekend rolls to the coming Monday). Open any `/teacher/...?today=YYYY-MM-DD` page and the UI uses that date for the dashboard,
  the session list and the attendance PUT (`?today=`) for the rest of the browser tab (sessionStorage); the banner "Use the real
  date" clears it. Seed now also creates a parent (`farah.malik@brightminds.test`) and a platform admin
  (`platform.admin@tutomax.test`, no academy), same dev password as the other demo users.

## 7. Misc

- `GET /api/health` -> `{ "status": "ok" }` (no auth). Already live.
- Interactive docs while the backend runs: `http://localhost:8000/docs`.

## 7b. Database field names (for Javeria and Quratulayn)
All in `app/models/`. Integer ids, `created_at` (UTC) on every table. Emails lowercased by the models.
- `User`: `id, academy_id, email, full_name, role, password_hash, is_active, email_verified, last_login_at, password_changed_at (v0.4), created_at`.
- `Invitation`: `id, academy_id, invited_by_id, email, full_name, role, token_hash (sha256 hex, unique), expires_at, used_at, created_at`.
- `OtpCode`: `id, user_id, code_hash, expires_at, attempts, consumed_at, created_at`.
- `PasswordResetToken`: `id, user_id, token_hash (unique), expires_at, used_at, created_at`.
- `SessionSetting`: `id, academy_id (unique, NULL = platform default), idle_timeout_minutes (default 30)`.
Need `last_sent_at` on OtpCode? Use `created_at` of the newest row, or ask ARJ for a column.

## 8. Open questions (resolve at scrum)

1. Minimum password rule: 8+ characters, at least one letter and one digit, implemented. (Quratulayn to confirm.)
2. Should login for a user whose OTP is pending resend the OTP automatically? Proposed: no, the OTP page has Resend.
3. Parent/Student landing routes (`/home`) are placeholders until Sprint 2.

## Changelog
- Day 9 (Javeria, docs only, no behaviour change): invitation edge cases written down (roles, platform admin gets 403, name rules, case); resend 429 wording made consistent (only the per-IP limit); 429 UI texts confirmed in a real browser. Final behaviour of sections 3 to 5 re-checked against a live server (8013).
- v0.6 (Day 6, ARJ): password rule also has a maximum of 128 characters (422 `Must be at most 128 characters.` on set-password and reset; login is unchanged). `TUTOMAX_OUTBOX_DIR` is now a setting in `core/config.py` (used by the console email backend). New setting `TUTOMAX_DEMO_MODE` (`settings.demo_mode`, default off, `dev.cmd` sets it): the intended switch for the `?today=` demo parameter in section 6 (to be wired by Quratulayn).
- v0.5 (Day 5, Quratulayn): section 6 bounds on dates and ids, demo `today`, attendance endpoints.
- Day 5 (Javeria, S1-16 done on my side): reset sets `password_changed_at`; OTP verify cookie uses `session_token_for`; per-IP limits on otp verify (20/10 min), otp resend (10/h) and forgot-password (10/h), 429 `rate_limited`; sections 2.6, 3.1, 4, 5. 409 `email_exists` message is now generic.
- v0.2 (Day 2): section 2 implemented. Added: integer ids and `Base`; 404 for other academy vs 403 for another tutor in the
  same academy; `/me` is the unwrapped user object plus `idle_timeout_minutes`; cookie/JWT/idle details (2.5); login rate
  limit (5 fails / 15 min) and 422 on login; `email_not_verified` carries `email`; dependencies and `ApiError` usage (2.4);
  DB field names (7b). No breaking change to v0.1 shapes.
- v0.1 (Day 1): first draft, ARJ.
- v0.3 (Day 3, Quratulayn): section 6 edge cases (cancelled, inactive class, idle timeout); detail adds `class_active`.
- v0.2 (Day 2): section 6 rewritten by Quratulayn to match the implemented tutor API.
- Day 2 (Javeria): sections 3 and 4 made concrete (invite expiry, 409, resend cancels, OTP limits). Implemented in S1-05/06.
- Day 3 (Javeria): section 5 implemented (S1-07); unknown-email OTP verify now answers like a first miss (attempts_left 4).
- Day 4 (Javeria, S1-16): OTP verify uniform answers, resend always 202, `is_active` checked on verify, atomic invite accept (no 500 on a race).
- v0.4 (Day 4, ARJ): section 2.6 session revocation after password change (`users.password_changed_at`, claim `pwd`, 401 `session_revoked`). Dev DB: the file must be reset once (`python -m app.db.devdb reset`).
