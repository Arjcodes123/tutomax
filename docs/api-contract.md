# Tutomax API contract - v0.19

Owner: Abdul Rehman Javaid. Status: **v0.19, Sprint 2 Day 8 (Sat 5 Dec 2026)**. Sections 1 to 7b (Sprint 1) are implemented
and tested. Of the Sprint 2 sections (9 to 15) each endpoint says **Built**, **To build** or **Outline** (shape may still
change). The changelog at the end lists every change. Shapes below are what we build to. If something has to change,
Abdul Rehman Javaid edits this file and announces it in the daily scrum. Sections owned by others are marked (Javeria) / (Qurat ul Ain).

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
- **Accounts (SRS v1.1, CR-01; replaces the Sprint 1 rule "no public registration"):** accounts come from invitations
  (FR-1.3), with two exceptions. A **tutor** may sign up with an academy code and then waits for the Academy Admin
  (`POST /api/signup/tutor`, section 10), the only public endpoint that creates an account. A **Platform Admin** is created
  by a setup command (section 9.1). Parents, students and admins cannot sign up.
- **User status:** `pending` (signed-up tutor, not approved) or `active` (everyone else, the default). It is separate from
  `is_active` (deactivation) and `email_verified` (OTP).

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
| 403 | `account_pending` | Signed-up tutor not approved yet. Go to `/pending` (section 2.7) |
| 403 | `academy_suspended` | The user's academy is suspended (login, OTP verify, invitation link, every signed-in call; 9.4) |
| 409 | `academy_exists` | Onboarding: an academy with this name exists (9.2) |
| 422 | `invalid_academy_code` | Sign-up: wrong, replaced or suspended academy's code (10.1) |
| 404 | `not_found` | Record does not exist, **or belongs to another academy** (we never reveal other tenants' data) |
| 410 | `invalid_link` | Invite/reset link expired or already used. Screen 06 / reset expired state |
| 422 | `validation_error` | Field errors |
| 429 | `rate_limited` | Too many tries (login, OTP, resend). Has `retry_after_seconds` |

## 2. Auth (Abdul Rehman Javaid) - screens 01, 02, 07, 08

### 2.1 `POST /api/auth/login`
Request:
```json
{ "email": "tutor@horizon.test", "password": "••••••••" }
```
200 (sets cookie `tutomax_session`):
```json
{ "user": { "id": 7, "email": "tutor@horizon.test", "full_name": "Sana Khan", "role": "tutor",
            "status": "active", "academy_id": 1, "academy_name": "Horizon Tutoring Academy", "email_verified": true },
  "redirect_to": "/teacher/dashboard" }
```
`redirect_to` by role: `academy_admin` -> `/admin/dashboard`, `tutor` -> `/teacher/dashboard`,
`parent` and `student` -> `/home`, `platform_admin` -> `/platform`. (Sprint 1 only builds the tutor page; the others can
show a placeholder.)

Errors: 422 `validation_error` (bad email format, empty password, `fields` per input), 401 `invalid_credentials` (same response for unknown email and wrong password, so we do not leak which accounts
exist), 403 `account_disabled`, 403 `academy_suspended` (only after a correct password, 9.4), 429 `rate_limited` (5 failed attempts for the same email within 15 minutes lock login for 15 minutes; body has
`retry_after_seconds`, also a `Retry-After` header; a successful login clears the counter).
Known trade-off (Sprint 1): the lockout is per email, so someone who knows an email can lock that user out for 15 minutes. Accepted. **Day 5 (S2-23):** the count is stored in the database (table `login_failures`, migration 0005, `app/auth/lockout.py`), so a server restart or a second server process no longer gives a fresh five tries; no shape or wording changed. **Day 8:** the per-IP counters of OTP verify, resend, forgot-password and sign-up, and the sign-up notice limit, are stored too (table `rate_hits`, migration 0010, `app/otp/ratestore.py`). Still in memory: the "no live code" miss counter for an address with no usable code, and the record of codes that a missing account would have received (they only shape the fake answers).
An invited user who has set a password but not yet entered the OTP gets 403 `email_not_verified`; the frontend sends them
to the OTP page (no cookie is set in that case). The error body also carries `"email"` so the page can prefill it.
**Exception (v0.8, CR-01 rule 9):** a tutor **sign-up** that has not passed the code step answers 401
`invalid_credentials`, the same as a wrong password, and counts towards the lockout (10.1).
Login emails are trimmed and lowercased by the server.

### 2.2 `POST /api/auth/logout`
No body. Always 204 and clears the cookie (even if the session was already expired). Every portal needs a logout button.

### 2.3 `GET /api/auth/me`
200: same `user` object as in login (no `redirect_to`), plus `"idle_timeout_minutes": 30` so the UI can warn before
expiry. The body is the user object directly, NOT wrapped in `{user: ...}` (confirmed for Maneeha).
401 `not_authenticated` / `session_expired` / `session_revoked` (password was changed after this cookie was issued, see 2.6); 403 `account_disabled` if the account was deactivated mid-session; 403 `academy_suspended` if the academy was suspended mid-session. Frontend calls this on app start to learn whether it is logged in.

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
- **User ids are never reused (v0.8):** `users` is created with SQLite `AUTOINCREMENT` (PostgreSQL sequences never
  reuse), so the cookie of a deleted account answers 401 `not_authenticated` and cannot open a newer account. A SQLite
  file made before this is reported as out of date: `dev.cmd -Reset`.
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

### 2.7 Pending tutors (Sprint 2, **Built** Day 1 in auth; FR-1.10, CR-01 rules 6 and 10)
- Every user object (login, `/me`, OTP verify) has `"status": "active" | "pending"`.
- A pending user signs in normally (200, cookie). The object has `"academy_id": null, "academy_name": null` (the keys stay),
  `redirect_to` is `"/pending"`, and `idle_timeout_minutes` is the platform value, never the academy's.
- Every route guarded by `require_roles` answers 403 `account_pending`, message "Your account is waiting for approval."
  (checked before the role, so it is the same on tutor, admin and platform routes). `/api/auth/me` and logout stay open.
  **Rule for new routes:** use `require_roles`. A route with only `get_current_user` must return no academy data.
- Approval takes effect at the next request; the same cookie keeps working. After a rejection the cookie answers 401
  `not_authenticated`.
- `POST /api/otp/verify` uses `redirect_for(user)` from `app.auth.router` for its `redirect_to` (**Built** Day 1,
  Javeria).
- A pending sign-up that has not entered the code cannot log in (401, 10.1).
- Frontend (**Built** Day 1, Maneeha): a signed-in user with `status = "pending"` is sent to `/pending` from every protected route, a 403
  `account_pending` from any call does the same, and `/pending` sends an active user on to their portal. The waiting screen
  names no academy; to re-check it calls `/me`.

## 3. Invitations (Javeria) - screens 05, 06

### 3.1 `POST /api/invitations` (academy_admin only)
```json
{ "email": "new.tutor@horizon.test", "full_name": "Ayesha Malik", "role": "tutor" }
```
201: `{ "id": 12, "email": "...", "role": "tutor", "expires_at": "2026-11-10T09:30:00Z", "email_sent": true }`. Role is one of `tutor`, `parent`,
`student` (anything else, including `academy_admin` and `platform_admin`: 422 on `role`, "Role must be tutor, parent or student."; a missing `role` gives the raw text "Field required"). `full_name` is trimmed, empty or blank is 422 "Name is required.", longer than 200 characters is silently cut to 200. The email is trimmed and lowercased (a differently cased address of an existing account is 409 too). Link valid 7 days. Email already registered (in any academy): 409 `email_exists` with the generic message "This email cannot be invited. Check the address or contact support." (PO decision Day 5, Qurat ul Ain: the text does not say where the account lives; trade-off: one bit of leak behind an admin login, because `users.email` is globally unique and a silent "free" answer would create an invite that dies at accept; real fix, one person in two academies, is a Sprint 2 data-model story). Inviting the same
email again cancels the older link (works as "resend"), **only once the new email has been sent** (v0.10).
**Open Academy Admin link (Day 4, Built):** an address that has an open (unused, unexpired) invitation with role
`academy_admin` in any academy is also 409 `email_exists` with the same generic text, so an invite cannot take over or
kill the platform's first-admin link.
**`email_sent` (v0.10, S2-20, Built):** false means the invitation email could not be sent. The invitation exists, any older
link stays valid, and the admin should invite again.
 Non-admin (tutor, parent, student and **platform_admin**): 403 `forbidden`; no session: 401 `not_authenticated`. There is no way to invite or create a platform admin in Sprint 1 (they exist only through the seed; FR-1.7 platform tooling is Sprint 2). A body that is not JSON gives 422 with the field name "0" (framework text, cosmetic). The academy comes from the admin's account (FR-1.4). The email contains
`/invite/accept?token=<token>`; in dev read it from `app/backend/outbox/*.json`.

### 3.2 `GET /api/invitations/{token}`
Used to fill screen 05 before the form is submitted.
200: `{ "full_name": "Ayesha Malik", "email": "...", "role": "tutor", "academy_name": "Horizon Tutoring Academy",
"invited_by_name": "Sana Khan" }`. 410 `invalid_link` -> screen 06 ("This link has expired or was already used.").

### 3.3 `POST /api/invitations/{token}/accept`
```json
{ "password": "...", "confirm_password": "..." }
```
201: `{ "email": "...", "otp_required": true, "email_sent": true }` (plus `"link_applied": true|false` only when the invitation named a class or a child, 12.2). The OTP email is sent now. No cookie yet.
**`email_sent` (v0.10, S2-20, Built):** false means the account exists but the code email could not be sent; Resend on the
code page sends a new code. The page must say it was not sent and offer Resend at once (**To build**, Maneeha).
 Errors: 410 `invalid_link`,
422 `validation_error` (min 8 characters, passwords must match).

**Sprint 2 change (S2-05, FR-1.12, Built Day 1):** the body gets `"linkedin_url"`. When the invitation's role is `tutor` it is
required: missing, empty or not a profile address is 422 `validation_error` on `fields.linkedin_url`, and the link is not
used up. For every other role it is ignored. Rule and message in 10.2. The page shows the field when 3.2 says
`"role": "tutor"`. Invited tutors are `status = "active"`.
Note (Built): invitations with role `academy_admin` exist too, created only by 9.2; screens 3.2 and 3.3 work for them
unchanged and OTP verify lands on `/admin/dashboard`. `POST /api/invitations` (3.1) still cannot create that role.
**v0.8:** while the academy is suspended, 3.2 and 3.3 answer 403 `academy_suspended`; the link is not used up and works
again after reactivation (if it has not expired).

## 4. OTP email verification (Javeria) - screen 05 step 2

- `POST /api/otp/verify` body `{ "email": "...", "code": "123456" }` -> 200 `{ "verified": true }` and the session cookie
  is set, response also has `user` and `redirect_to` as in login. Errors: 422 `otp_invalid` (with `attempts_left`),
  429 `rate_limited`. **Day 4 (S1-16):** `otp_expired` (410) is no longer returned: an expired code, no live code, an
  unknown, verified or deactivated account all answer 422 `otp_invalid` exactly like a wrong guess (attempts_left counts
  down 4..0, then 429 after 5 misses, also for unknown emails), so nothing reveals that an account exists. The UI shows
  "not correct or expired, request a new one" and keeps Resend visible.
- `POST /api/otp/resend` body `{ "email": "..." }` -> always 202 `{ "resend_available_in_seconds": 60 }`. **Day 4
  (S1-16, Abdul Rehman Javaid decision):** the per-ACCOUNT checks no longer answer 429; inside the 60 s cooldown or over 5 codes per hour the answer is the same 202
  and nothing is sent. The only 429 resend can return is the per-IP limit below. The body always says 60 (the real wait is not exposed).
- Codes are 6 digits, valid 10 minutes (confirmed, S1-06). 5 wrong guesses lock the code: 429 `rate_limited`, user must
  resend. Resend: 60 s cooldown, max 5 codes per hour. A new code cancels the previous one.
- `otp_invalid` and `otp_expired` use the standard error format (`attempts_left` is a sibling of `message`). Unknown or
  already-verified emails get `otp_invalid` on verify and a silent 202 on resend (no account enumeration).
- Verify sets the same `tutomax_session` cookie as login.
- **Timing (Sprint 2 Day 7, S2-23, Javeria):** resend looks up the account and sends the email after the 202 has gone
  out (like forgot-password), so a slow mail provider cannot show which addresses have an unfinished account. A script
  should wait a moment before reading the outbox. Shape and wording unchanged.
- **Failed email (v0.10, S2-20, Built):** a code whose email fails is discarded: it does not count towards the 60 s
  cooldown or the 5 per hour, and older codes are cancelled only once the new email has been sent. The replies do not
  change (nothing reveals whether an account exists).
- **Per-IP limits (Day 5, S1-16):** `POST /api/otp/verify` 20 requests per 10 minutes per IP, `POST /api/otp/resend`
  10 per hour per IP. Over the limit: 429 `rate_limited` with `Retry-After` and `retry_after_seconds`, message "Too many
  requests from this device. Please try again later." This also applies to `resend` (which otherwise never returns 429).
  The count ignores whether the email exists, so it leaks nothing. The UI shows the message plus the wait ("Try again in about 7 minutes" / "in 57 minutes", from `retry_after_seconds`) and keeps the Resend button visible. Verified in Chrome on Day 9 for forgot ("Too many requests. Try again in 60 minutes."), verify and resend.
  The IP is the socket address (X-Forwarded-For is not trusted); behind the Vite proxy everyone shares one IP.
  Stored in the database (`rate_hits`, Day 8), so a restart or a second process keeps them. `TUTOMAX_DISABLE_IP_LIMITS=1` switches them off (browser test runs).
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
- **Failed email (v0.10, S2-20, Built):** a reset link whose email fails is discarded and does not count towards the 3 per
  hour; older links are cancelled only once the new email has been sent. Still 202.
- **Unfinished tutor sign-up (PO decision 6, Built Day 4):** an account that is `pending` and has never passed the OTP
  gets no reset link. The reply is the same 202; the email (`kind` `signup_unfinished`) says the sign-up was not
  finished and to sign up again with the academy code (link `{TUTOMAX_FRONTEND_URL}/signup`; no academy name, nothing
  typed at sign-up), at most 5 per address per hour (the cap of the sign-up notice). A reset link of such an account
  that was issued earlier answers 410 `invalid_link`, so a reset can never stand in for the email check. A pending
  tutor who has verified the email (waiting for approval) gets a normal link.
- **Day 5 (S1-16):** a successful `POST /api/auth/reset-password` sets `users.password_changed_at`, so every session
  cookie issued before it answers 401 `session_revoked` (contract 2.6). The caller of reset has no cookie (200 only
  `{ "message": "Password updated" }`), the user logs in again with the new password.
- **Per-IP limit (Day 5):** `POST /api/auth/forgot-password` accepts 10 requests per hour per IP, then 429
  `rate_limited` (with `Retry-After`). The limit counts every request, known email or not, so it leaks nothing. This is
  the only 429 forgot-password can return. Reset itself has no IP limit (256-bit tokens).

## 6. Tutor API (Qurat ul Ain) - screens 33, 34, 41 - v0.2 (Day 2, implemented in `app/teacher_api.py`)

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

- **v0.5 (Day 5, Qurat ul Ain):** `week_start` and `today` must be between 2000-01-01 and 2100-12-31, `{id}` between 1 and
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

## 7b. Database field names (for Javeria and Qurat ul Ain)
All in `app/models/`. Integer ids, `created_at` (UTC) on every table. Emails lowercased by the models.
- `User`: `id, academy_id, email, full_name, role, password_hash, is_active, email_verified, last_login_at, password_changed_at (v0.4), status (v0.7: UserStatus.PENDING / ACTIVE, default active; `user.is_pending`), linkedin_url (v0.7, nullable, max 200), created_at`.
- `Academy` (v0.7): `id, name (unique), is_active (false = suspended), join_code (8 chars, unique, filled in automatically on insert), currency (3 letters, default PKR), tax_rate (percent 0-100, Decimal, default 0), created_at`.
  Helpers in `app.models.academy`: `find_academy_by_join_code(db, typed)` (any case, spaces trimmed, active academies only,
  else None) and `unused_join_code(db)` (use it to regenerate).
- Existing dev database files are out of date: `dev.cmd -Reset` (or `python -m app.db.devdb reset`) once.
- v0.8: `Enrollment.transferred_from_id` (nullable, unique, 12.4); `users` ids are never reused (2.5).
- `Invitation`: `id, academy_id, invited_by_id, email, full_name, role, token_hash (sha256 hex, unique), expires_at, used_at, created_at`.
- `OtpCode`: `id, user_id, code_hash, expires_at, attempts, consumed_at, created_at`.
- `PasswordResetToken`: `id, user_id, token_hash (unique), expires_at, used_at, created_at`.
- `SessionSetting`: `id, academy_id (unique, NULL = platform default), idle_timeout_minutes (default 30)`.
Need `last_sent_at` on OtpCode? Use `created_at` of the newest row, or ask Abdul Rehman Javaid for a column.

## 8. Open questions (resolve at scrum)

1. Minimum password rule: 8+ characters, at least one letter and one digit, implemented. (Qurat ul Ain to confirm.)
2. Should login for a user whose OTP is pending resend the OTP automatically? Proposed: no, the OTP page has Resend.
3. Parent/Student landing routes (`/home`) are placeholders until Sprint 2.
4. **Decided (Qurat ul Ain, Sprint 2 Day 1):** onboarding asks the first admin's name and email (9.2), although screen
   56 shows only the email.
5. **Decided (Qurat ul Ain and Javeria, Sprint 2 Day 1):** a new sign-up for an email whose earlier sign-up is still
   pending AND unverified replaces it; verified, active and invited accounts are never replaced. The old codes and reset
   links die with it (10.1).
6. (Sprint 2, lecturer) Transfer to another academy: see the design proposal in 12.5.

## 9. Platform Admin (Abdul Rehman Javaid) - S2-04, screens 55-58, FR-8.1, FR-1.8

### 9.1 Setup command (**Built**)
`python -m app.platform.create_admin --email <email> --name "<name>"` from `app/backend`. Asks for the password twice (or
reads `TUTOMAX_PLATFORM_ADMIN_PASSWORD`). Works on an empty database (Day 4, checked: on SQLite it creates a missing file
and the tables; the API then starts on it with no seed, and `alembic upgrade head` on an empty file first gives the same
result; any other database needs `alembic upgrade head` first, section 14). Exit 1 with a message for bad input or an existing
email (nothing is changed). Sign in with the normal `/api/auth/login`; `redirect_to` is `/platform`.

All routes below: `platform_admin` only. Others 403 `forbidden`, no session 401.

### 9.2 `POST /api/platform/academies` (**Built**) - screen 56
```json
{ "name": "Crescent Tutors", "currency": "PKR", "tax_rate": 16.5,
  "admin_email": "head@crescent.test", "admin_full_name": "Hina Shah" }
```
All five required. `name` and `admin_full_name`: trimmed, 1 to 200. `currency`: 3 letters, stored upper case.
`tax_rate`: percent, 0 to 100, at most 2 decimals. 201:
```json
{ "academy": { "id": 3, "name": "Crescent Tutors", "currency": "PKR", "tax_rate": 16.5, "join_code": "K7M2QX9D",
               "is_active": true, "created_at": "2026-11-26T09:30:00Z" },
  "admin_invitation": { "id": 4, "email": "head@crescent.test", "full_name": "Hina Shah",
                        "expires_at": "2026-12-03T09:30:00Z" },
  "invitation_email_sent": true }
```
The invitation (7 days) is a normal invite link with role `academy_admin`. `invitation_email_sent: false` means the
academy exists but the email failed. Errors: 422 `validation_error`; 409 `academy_exists` (name, any case); 409
`email_exists` (the admin email already has an account, or since v0.10 an open invitation anywhere; the message says
which). Nothing is created on any error.

### 9.3 `GET /api/platform/academies` (**Built**) - screen 55
200 `{ "academies": [ { ...the academy object above, "user_count": 12,
"admin": { "full_name", "email", "state": "joined" | "invited" | "invite_expired" } | null } ] }`, alphabetical.

### 9.4 `GET /api/platform/academies/{id}` (**Built** Day 2) - screen 57
200: the list object of 9.3 plus `"class_count", "student_count", "tutor_count"`. Classes counted are the active ones;
students and tutors are accounts that are active, verified and not pending (`user_count` counts every account). Unknown
id 404; an id outside 1 to 2147483647 is 422.

### 9.5 Suspend and reactivate (**Built** Day 2) - screen 58
`POST /api/platform/academies/{id}/suspend` and `/reactivate` (no body): 200 with the academy object of 9.2. Repeating
the call changes nothing. Nothing is deleted. While suspended:
- login (after a correct password), OTP verify, invitation read and accept (3.2, 3.3) and **every signed-in request**
  of its users answer 403 `academy_suspended`, "Your academy's access to Tutomax is suspended. Contact your academy."
  No academy name in the reply. A live session ends at its next request and works again after reactivation if it has
  not idled out. Logout still works.
- its academy code counts as invalid at sign-up (10.1).
- **Not blocked:** a pending sign-up still reaches the waiting page (it has no access anyway, and the answer would tell
  the applicant something about the academy, CR-01 rule 6); forgot/reset password still works (no access follows).
- Frontend (**Built** Day 2, Maneeha, S2-02, in review): a 403 `academy_suspended` from any call signs the user out to
  `/login` and shows the message, like `account_disabled`. No logout call, so the session works again after
  reactivation.

### 9.6 `POST /api/platform/academies/{id}/admin-invitation` (**Built** Day 2)
`{ "email", "full_name" }`, both required (validated as in 9.2). A new 7-day invite for the first Academy Admin; every
older open admin invite of that academy stops working **once the new email has been sent** (v0.10; after
`invitation_email_sent: false` the older links still work), so a wrong address can be corrected. 409 `email_exists` also
when the address has an open invitation other than this academy's admin invite. 201:
`{ "admin_invitation": { "id", "email", "full_name", "expires_at" }, "invitation_email_sent": true }`.
Errors: 404; 409 `academy_inactive` (suspended); 409 `admin_exists` (an Academy Admin account exists, verified or not:
they use the code page or forgot password); 409 `email_exists`.

Pages (**Built** Day 2, `app/frontend/src/platform/`): `/platform` (screen 55), `/platform/academies/new` (56),
`/platform/academies/{id}` (57 overview and 58). The Users and Settings tabs are not built (S2-22, S2-21).

## 10. Tutor sign-up (Javeria) - S2-05, screens N1-N3, FR-1.9, 1.10, 1.12, NFR-14. **Built** (Day 1)

### 10.1 `POST /api/signup/tutor` (public)
```json
{ "full_name": "Ali Raza", "email": "ali.raza@example.test", "password": "...", "confirm_password": "...",
  "linkedin_url": "<profile address, see 10.2>", "academy_code": "k7m2qx9d" }
```
There is no role field; extra fields such as `role` are ignored and the account is always a tutor.
202 (no cookie):
```json
{ "email": "ali.raza@example.test", "otp_required": true,
  "message": "Your application will be accepted or rejected based on the academy's approval." }
```
Then the existing `/api/otp/verify` and `/api/otp/resend` (section 4); verify returns the pending user and
`redirect_to: "/pending"`.

**Login before the code (decided Day 2, Abdul Rehman Javaid; replaces the v0.7 text):** 401 `invalid_credentials`,
exactly like a wrong password, lockout included. Reason: with 403 `email_not_verified` anyone holding an academy code
could sign up with a victim's address and then log in with the chosen password: 403 meant "was not registered", 401
meant "already registered", which breaks CR-01 rule 9. Cost, accepted: an applicant who closed the code page and tries to
sign in sees "Incorrect email or password"; the way back is to sign up again, which replaces the unfinished sign-up and
sends a new code. Invited accounts keep 403 `email_not_verified`. Built in `app/auth/router.py`.

Order of checks:
1. Rate limit: 10 requests per hour per IP, every request counts (also wrong codes and field errors). 429 `rate_limited`
   with `retry_after_seconds` and `Retry-After`. `TUTOMAX_DISABLE_IP_LIMITS=1` switches it off.
2. Field validation, 422 `validation_error`: `full_name` ("Name is required.", cut to 200), `email` ("Enter a valid email
   address."), `password` (rule 2.5), `confirm_password` ("Passwords do not match."), `linkedin_url` (10.2),
   `academy_code` empty ("Enter your academy code.").
3. Code: not found, replaced or suspended is 422 `invalid_academy_code`, message "That academy code is not valid. Please
   check the code with your academy.", same text also in `fields.academy_code`. Nothing is created, no email.
4. Email: new -> user with `role=tutor`, `status=pending`, `email_verified=false`, the code's academy, OTP sent.
   Already registered -> **same 202 body**, nothing created or changed, a notice email to the owner. Hash the password on
   both paths so timing does not tell them apart. An earlier sign-up that is still pending AND unverified is not
   "registered": it is replaced by the new one (open question 5). In the same transaction every unused code and reset
   link of the earlier sign-up is cancelled. The limit of 5 codes per hour still holds.
No response or email before approval contains the academy's name, id or any other detail.
Notice emails: at most 5 per hour per address (stored in `rate_hits` as a hash of the address, Day 8).
Exception to check 1: a body that is not JSON gets 422 and does not count against the limit (it checks no code and
creates nothing).

### 10.2 LinkedIn profile address (sign-up and 3.3)
Accept `linkedin.com/in/<handle>`, with or without `https://`, with or without `www.` or a two-letter country subdomain
such as `pk.`; host in any case; surrounding spaces and one trailing slash ignored. Handle: 3 to 100 characters, letters,
digits, `-`, `_`, `%`. Reject everything else: other schemes (including `http://`), company or school pages, look-alike
domains, extra path, query or fragment. Stored as `https://www.linkedin.com/in/<handle>` in `User.linkedin_url`. The
server never fetches it. Message: "Enter your LinkedIn profile address, for example linkedin.com/in/your-name."

## 11. Join requests and academy code (Javeria API, Maneeha page) - S2-07, screen N4, FR-1.11, 1.12. API **Built**, page **To build**
(Day 3; shapes unchanged from Day 2. API in `app/join_requests/`, page at `/admin/join-requests`. A 404 carries the
message "We could not find that request. It may already have been decided.": reload the list.)

All `academy_admin` only (`require_roles`), always the admin's own academy. Wrong role 403, no session 401, suspended
academy 403 `academy_suspended`.

- `GET /api/join-requests` -> 200 `{ "requests": [ { "id": 21, "full_name": "Ali Raza", "email": "...",
  "linkedin_url": "<stored profile address, 10.2>", "requested_at": "2026-11-26T09:30:00Z" } ] }`. Only users with
  `role=tutor`, `status=pending`, `email_verified=true`, `is_active=true`. `id` is the user id, `requested_at` is
  `created_at`. Oldest first, ties by id. The length equals `pending_join_requests` of 12.1.
- `POST /api/join-requests/{id}/approve` (no body) -> 200 `{ "id": 21, "status": "active", "email_sent": true }`; email
  "You can now sign in" (may name the academy). `email_sent: false` means approved but the email failed.
- `POST /api/join-requests/{id}/reject` (no body) -> 204. The account is deleted: first its `OtpCode` and
  `PasswordResetToken` rows (foreign keys are on), then the user, in one transaction. Neutral email without the
  academy's name; a failed email does not undo the reject. The email can sign up again. The old cookie answers 401
  (ids are never reused, 2.5).
- Approve and reject must **claim atomically** (`UPDATE` / `DELETE ... WHERE id = ? AND academy_id = ? AND
  status = 'pending' AND email_verified`, then check the row count), so two clicks or approve against reject cannot both
  win. Another academy's id, an unknown id, a non-tutor, an unverified, deactivated or already decided request: 404
  `not_found`. `{id}` bounded 1 to 2147483647, else 422.
- `GET /api/join-requests/code` -> 200 `{ "join_code": "K7M2QX9D" }`.
- `POST /api/join-requests/code/regenerate` (no body) -> 200 `{ "join_code": "<new>" }`
  (`academy.join_code = unused_join_code(db)`). The old code stops working at once; requests already made stay.
- Page: render `linkedin_url` as a link with `target="_blank" rel="noopener noreferrer"`; ask before Reject and before
  Regenerate.

## 12. Academy Admin: invites, classes, enrollment - **Outline only**, owners fix the details before building

### 12.1 Dashboard (Qurat ul Ain, S2-10, screens 09, 10) - shape **confirmed** (Day 1), **Built** (Day 2)
`GET /api/admin/dashboard` -> `{ "academy_name", "active_classes", "enrolled_students", "pending_join_requests" }`.
`active_classes`: classes of the academy with `is_active`. `enrolled_students`: distinct students with an enrollment
active today in an active class. `pending_join_requests`: pending tutors with a verified email (the list of 11).
Empty state (screen 10) when `active_classes` is 0. **Billing keys (Built Day 5, additive):** `currency` (the academy's), `revenue_mtd` (string, 2 decimals: the `total`, tax included, of this academy's invoices with `paid_at` on or after the 1st of the server month; 0.00 until S2-15 sets `paid_at`) and `overdue_invoices` (count of unpaid invoices past their due date). `academy_admin` only,
own academy only, "today" is the server date. S2-07 can reuse `pending_join_requests_query` (`app/admin/dashboard.py`)
so the list and the count cannot differ.

### 12.2 Invitations (Javeria API, Maneeha page, S2-08, screen 11 area, FR-1.3, 1.4) - **Outline**
- `POST /api/invitations` (3.1, Built) gains optional `class_id` (role student) and `child_user_id` (role parent); both
  must belong to the admin's academy (else 404). The link is applied when the invite is accepted: `class_id` becomes an
  enrollment under the rules of 12.4, starting that day. The tables are agreed and **Built** (Day 5, migration 0004,
  models `Invitation.class_id`, `Invitation.child_user_id` and `ParentChild` in `app/models/family.py`: `id, parent_user_id,
  child_user_id, created_at`, unique pair, no academy column, so the API must check that both users belong to the
  admin's academy and have the right roles; a parent may have several children and a child several parents).
- `GET /api/invitations` (**Built** Day 4) -> `{ "invitations": [ { "id", "email", "full_name", "role", "created_at",
  "expires_at", "state": "open" | "expired" } ] }` (unused invitations of this academy; newest first; a used or replaced
  one is gone). One row per address (after a failed resend email the newest). Academy Admin invitations are the
  Platform Admin's and are not listed. No token or link is ever returned. A new academy gets `[]`.
- `POST /api/invitations/{id}/resend` (**Built** Day 4) -> 201, same shape as 3.1 (`id` is the new invitation, `email_sent`
  as there); same email, name and role; the old link stops working once the new email has gone out (not after
  `email_sent: false`). Works on an expired one. Errors: 404 `not_found` (unknown, another academy's, or an Academy
  Admin invitation); 409 `invitation_used` (accepted or already replaced); 409 `email_exists` (the address has an
  account meanwhile, or an open Academy Admin link; generic text as in 3.1); 422 for an id outside 1 to 2147483647.
  Resend has no limit of its own yet. Resend carries the old `class_id` and `child_user_id`.
- **`class_id` and `child_user_id` (Built Day 5, Javeria).** Checked when the invitation is made: `class_id` only with
  role `student` (else 422 on `class_id`), `child_user_id` only with role `parent` (else 422 on `child_user_id`); a
  value that is not an integer from 1 to 2147483647 is 422; the class must be an active class of the admin's academy
  (unknown or another academy's: 404 `not_found`; deactivated: 409 `class_inactive`; already ended: 422 on `class_id`);
  the child must be an active student of the academy (else 404). Applied when the invitation is **accepted**: the student
  is enrolled from today (from the class start if it has not begun); the parent gets one `parent_children` row. The checks
  are made again then; if one fails (class deactivated or ended, child deactivated in the 7 days between) the account is
  still created and 3.3 answers `"link_applied": false`; the admin then enrolls by hand. The key `link_applied` is only
  in the answer when the invitation named a class or a child. `GET /api/invitations` rows also carry `class_id`,
  `class_name`, `child_user_id`, `child_name` (null when none). Not built: adding a second child to an existing parent
  (an address with an account cannot be invited again); no page for it.

### 12.3 Classes, tutors, schedule (Qurat ul Ain, S2-09, screens 12-16, FR-2.1 to 2.3) - classes and tutor assignment
**Built** (classes Day 2, subjects and schedule API Day 3). Pages: class list, add, edit and deactivate (screens 12,
13, 16) **Built** Day 3; pages for subjects and the schedule **Built** Day 4: `/admin/classes/tutors` (subjects as a
comma-separated list per tutor) and `/admin/classes/{id}/schedule` (screen 15, rows of day, start and end; the reply's
`sessions_changed` is shown). Assigning a tutor (screen 14) stays the tutor field of the class form (screen 13).
All under `/api/admin`, `academy_admin`, another academy's or an unknown id 404.
- Class object: `{ "id", "name", "subject", "code", "room", "start_date", "end_date", "is_active",
  "tutor": { "id", "full_name" }, "schedule": [ { "weekday": 0, "start": "09:00", "end": "10:00" } ],
  "enrolled_count" }` (`enrolled_count`: students active today).
- `GET /api/admin/tutors` -> `{ "tutors": [ { "id", "full_name", "email", "subjects": [], "linkedin_url" } ] }`;
  pending, unverified and deactivated accounts are never listed or assignable.
- `GET /api/admin/classes` -> `{ "classes": [...] }`; `GET /api/admin/classes/{id}`.
- `POST /api/admin/classes` (201) and `PUT /api/admin/classes/{id}`: `{ "name", "subject", "code", "room",
  "start_date", "end_date", "tutor_user_id" }`. The model requires a tutor, so creating a class needs one. Lengths as
  the `Class` model (120, 120, 30, 60); code unique in the academy: 409 `class_code_exists`.
- `POST /api/admin/classes/{id}/deactivate`: history kept, no new sessions, no new enrollments (12.4 already refuses).
- `PUT /api/admin/classes/{id}/tutor` `{ "tutor_user_id" }`.
- `PUT /api/admin/tutors/{id}/subjects` `{ "subjects": ["Mathematics"] }` -> 200 the tutor object (as in the list).
- `PUT /api/admin/classes/{id}/schedule` `{ "slots": [ ... ] }` -> 200 the class object plus
  `"sessions_changed": { "created", "updated", "removed", "kept" }`.
- Do not define `/admin/students` or `/admin/enrollments`: they are in `app/enrollment/` (12.4).

Details fixed while building (Day 2, `app/admin/`):
- `schedule` in the class object is `[]` for a new class. Slots come back sorted by weekday and start.
- `GET /api/admin/classes`: active and deactivated, by name.
- Create and PUT: `name`, `subject`, `code` required, trimmed; `room` optional (empty means null); `end_date` may be
  null; dates are `YYYY-MM-DD` between 2000 and 2100, end not before start (422 on `end_date`). PUT sends every field.
- `code` is unique in the academy **ignoring capitals**; 409 `class_code_exists` carries `fields.code`.
- A `tutor_user_id` that is not an assignable tutor of the academy is 404 `not_found`. Keeping the class's current
  tutor is allowed even if that account was deactivated since.
- PUT may not move `start_date` after, or `end_date` before, an existing enrollment or session: 422 on that field. In a
  class with a weekly schedule, unmarked scheduled sessions after today do not block: they follow the new dates.
- A deactivated class: PUT and PUT tutor answer 409 `class_inactive`; deactivate again answers 200. No reactivation.
- Create, edit, tutor change and deactivate return the class object (create 201, the others 200).

Details fixed while building (Day 3, `app/admin/`, table `tutor_subjects`, migration 0003):
- Subjects: the whole list is sent; each 1 to 120 characters, trimmed, repeats in other capitals merged, at most 20;
  422 on `subjects` (or `subjects.N` for a wrong type). Only an assignable tutor of the academy, else 404; two saves at
  once 409 `conflict`. Subjects describe a tutor; they do not limit which classes the tutor can be given.
- Slots: at most 21; `weekday` 0 to 6 (number), `start` and `end` "HH:MM", end after start, no two overlapping on one
  day (back to back is fine). 422 with `fields` such as `slots.1.start`. `[]` clears the schedule. Deactivated class 409
  `class_inactive`; two saves at once 409 `conflict`.
- Sessions: nothing before today is created or changed. Today's sessions stay; today's are created only if the class
  has none today. After today, sessions with attendance and cancelled ones stay (a new slot overlapping one is skipped
  on that date); all others are created, given the new end time, or removed. Inside the class dates and at most 364
  days ahead (saving again extends). Changing the class dates does the same.
- Not checked: one tutor booked in two classes, or one room used twice, at the same time. Dev SQLite may reuse the id
  of a removed session later (PostgreSQL does not).

### 12.4 Students and enrollment (Abdul Rehman Javaid, S2-09, screens 17-21, FR-2.4, 2.5, 2.8) - **Built** (Day 2)
Pages (Qurat ul Ain, **Built** Day 4, `src/admin/Enrollment.tsx`): `/admin/enrollment` list (17, cards, no filter or
paging yet), `/admin/enrollment/new` (18, with the mid-term note of 20 when the start is after the class start),
`/admin/enrollment/{id}/transfer` (19; the enrollment is found in the list, there is no GET for one). Screen 21 (student
detail and history) **Built** Day 8 at `/admin/enrollment/students/{id}` (12.6); the list has name, class and status filters (done in the page on the loaded list).
All `academy_admin`, own academy only; another academy's or an unknown id 404.
- `GET /api/admin/students` -> `{ "students": [ { "id", "full_name", "email" } ] }`: active, verified, approved
  students, by name.
- Enrollment object: `{ "id", "class_id", "class_name", "subject", "class_active", "student_user_id", "student_name",
  "start_date", "end_date" (or null), "status": "Active|Ended|Upcoming" (relative to the server date),
  "present_count", "absent_count", "transferred_from_id", "transferred_to_id" }`.
- `GET /api/admin/enrollments[?class_id=&student_user_id=]` -> `{ "enrollments": [...] }`, by class name, student name,
  start date. Screen 17 is the unfiltered list, screen 21 the `student_user_id` filter.
- `POST /api/admin/enrollments` `{ "class_id", "student_user_id", "start_date": "YYYY-MM-DD", "end_date" (optional) }`
  -> 201 the object. All dates inclusive and inside the class dates; mid-term starts are normal (screen 20). Errors:
  422 `validation_error` on `start_date` / `end_date`; 404 class or student; 409 `class_inactive`,
  `enrollment_overlap` (same student and class, overlapping dates).
- `POST /api/admin/enrollments/{id}/transfer` `{ "new_class_id", "transfer_date" }` -> 200
  `{ "ended": {...}, "created": {...} }` (screen 19). The old enrollment ends ON the transfer date, the new one starts
  the next day and keeps the old planned end date if it was later (cut to the new class's end), else it is open.
  Attendance stays on the old enrollment. Errors: 422 on `new_class_id` (same class) or `transfer_date` (before the old
  start, or the next day is outside the new class's dates); 409 `class_inactive`, `enrollment_ended`,
  `already_transferred`, `attendance_after_date` (marks exist after that date), `enrollment_overlap`,
  `student_inactive`, `conflict`.
- Not built: editing or deleting an enrollment. Known limit: two different start dates for one student and class sent in
  the same instant could both pass the overlap check.
- New column `enrollments.transferred_from_id` (unique): reset dev databases.

### 12.5 Transfer to another academy (FR-2.8) - **Built Day 8 in the safe form: "leave", not "move"**
The problem: one email is one account (`users.email` unique) and one account has one academy. History is scoped through
`Class.academy_id`, so it already stays with the old academy; moving `users.academy_id` would hide that history from the
old academy's screens (and show another academy's rows to the new one). Lecturer question 5 is still unanswered.
- **Decision (PO, Day 8), inside "one email, one academy":** a student is never moved. The old academy **ends** the
  student's time (`POST /api/admin/students/{id}/leave`, 12.6), which ends open enrollments on a chosen day and switches
  the account off; nothing is deleted, so attendance, grades and invoices stay with the old academy (FR-2.7). The new
  academy then **invites the student with a different email address** (3.1) and enrolls them as a new student.
  The two academies never see each other's data.
- **Why this and not the others:** a membership table (one account, many academies) is the better model but changes
  login, every academy-scoped query and the session (too big and too risky for Day 8). Re-pointing `academy_id` is unsafe
  (above). A link table between the two accounts (`student_transfers`) needs a migration and the Platform Admin to write
  it; it is optional bookkeeping and was **not built**, so there is no automatic link between the old and the new account.
- Known limits: the old account cannot be switched on again from any screen (the Platform Admin may do it in the
  database); unpaid invoices stay on the old account and are reported in the reply; parents linked to the child are left
  untouched (a parent may have other children).

### 12.6 Student detail and leaving (Qurat ul Ain, S2-09, screen 21) - **Built** Day 8 (`app/admin/students.py`)
`academy_admin`, own academy only; another academy's id, an unknown id or a user who is not a student is 404; a
deactivated student's record stays readable. Both routes are read from the same functions the student's own pages use.
- `GET /api/admin/students/{id}` -> `{ "student": { "id", "full_name", "email", "is_active" }, "status": "Active" |
  "Upcoming" | "Ended" | "Not enrolled" | "Account off", "attendance": { "present", "absent", "percent" },
  "history": [ { "date", "class_name", "status", "term_name" } ] (newest first, at most 300), "history_truncated",
  "enrollments": [ enrollment object of 12.4 ], "latest_grade": { "score", "class_name", "term_name" } | null,
  "grades": [ the rows of 15.4 ], "invoices": { "currency", "amount_owed", "list": [ invoice object of 13.4 ] } }`.
  Attendance counts the same rows as section 19 (sessions not cancelled, not after today).
- `POST /api/admin/students/{id}/leave` `{ "leave_date": "YYYY-MM-DD" }` -> 200 `{ "student_id", "leave_date",
  "enrollments_ended", "amount_owed", "currency" }`. Open enrollments, and those ending after the date, end ON the date;
  ones that ended earlier are untouched; the account is switched off (`is_active` false, sign-in refused). 422 on
  `leave_date` (the message names the earliest allowed day: the last enrollment start or the last recorded attendance;
  also a bad date text); 409 `student_inactive` when already off; 404 as above.

## 13. Billing (S2-14, FR-4.1 to 4.3, 4.7, NFR-7, screens 22-26)
Split (agreed, confirmed by Javeria Day 2):

| Part | Who | State |
|---|---|---|
| Tables `fee_structures`, `invoices`, `invoice_lines`, migration 0002 | Abdul Rehman Javaid | **Built** Day 3 |
| `app/billing/calc.py`: money, rounding, tax on the invoice total, paid / unpaid / overdue | Abdul Rehman Javaid | **Built** Day 3 |
| Fee structure API and invoice list / detail API | Javeria | **Built** Day 3 |
| Generation on the billing cycle without duplicates, resend reminder | Javeria | **Built** Day 4 |

`Payment` and the gateway are S2-15 (Javeria), section 16. Pages of screens 22-25 (Qurat ul Ain, **Built** Day 5): `/admin/fees` (list), `/admin/fees/new`, `/admin/fees/:id/edit`, `/admin/fees/invoices` (counts and status filter), `/admin/fees/invoices/:id` (with the single-invoice reminder button). Screen 26 "reminder to all" is cut (PO, Day 5).

### 13.1 Tables (`from app.models import FeeStructure, Invoice, InvoiceLine, BILLING_CYCLES`)
- `FeeStructure`: `id, academy_id, class_id (None = academy-wide), name (120), amount (> 0, before tax),
  billing_cycle ("monthly" | "quarterly"), is_active, created_at`.
- `Invoice`: `id, academy_id, enrollment_id, student_user_id, fee_structure_id, period_start, period_end, due_date,
  currency, tax_rate, subtotal, tax_amount, total, paid_at (None until S2-15 sets it), created_at (= issued), lines`.
- `InvoiceLine`: `id, invoice_id, description (200), amount`.
- **Unique `(student_user_id, fee_structure_id, period_start)`** (NFR-7). So an academy-wide fee is charged once per
  student however many classes they take. `enrollment_id` is then their earliest enrollment in the period.
- Currency, tax rate and amounts are copied onto the invoice; later changes do not alter issued invoices.
- No status column: it is derived (13.2). The SRS data dictionary lists `status`; the same three values come out.

### 13.2 `app.billing.calc` (**Built** Day 3; constants `PAID`, `UNPAID`, `OVERDUE`, `INVOICE_STATUSES`)
- `money(value) -> Decimal`: 2 decimals, half up. Takes `Decimal`, `int` or `str`; a float raises `TypeError`. In
  replies: `str(money(v))`.
- `invoice_totals(line_amounts, tax_rate) -> InvoiceTotals(subtotal, tax_amount, total)`: tax is computed once, on the
  subtotal (FR-4.3). `ValueError` for no lines, a negative line or a rate outside 0 to 100.
- `invoice_status(paid_at, due_date, today) -> "paid" | "unpaid" | "overdue"`: paid when `paid_at` is set; overdue when
  not paid and `today > due_date` (the due day itself is still unpaid).

### 13.3 Generation rules (decided by the Product Owner, Day 3; code **Built** Day 4, `app/billing/generate.py`, Javeria)
- Periods are calendar months (`monthly`) or calendar quarters from January (`quarterly`).
- **No part periods:** the full amount when an enrollment covers any day of the period (class fee: an enrollment in that
  class; academy-wide fee: any enrollment). No pro-rata, credit or refund.
- An academy-wide fee is charged once per student and period.
- **Transfer (not charged twice):** skip the class fee of a transferred enrollment for a period when an earlier
  enrollment of its `transferred_from_id` chain covers a day of that period AND that class has a fee of the same billing
  cycle that is active, or already invoiced to this student for that period. So the old class's fee covers the month (or
  quarter) of the move and the new fee starts with the next one; if the old class has no such fee, the new one is
  charged. The result must not depend on whether generation ran before or after the transfer. Known limit: classes with
  different billing cycles are both charged.
- **Replaced fee (PO, Day 3):** skip fee F for a student and period when that student already has an invoice for the period
  from a **deactivated** fee of the same class (or academy-wide) and billing cycle that was created before F. So a
  replacement starts with the next period, and two fees that exist side by side are both charged.
- `due_date` = issue date + 14 days. Inactive fee structures, inactive classes and deactivated students get no new
  invoices.
- A function plus a command, safe to run again: an `IntegrityError` on the unique key means "already issued", skip it.
  The reminder only sends and reports `email_sent` (history and retry: S2-19). Admin pages of screens 22 to 26:
  Qurat ul Ain.
- **How it is built (Day 4):** `generate_invoices(db, today, academy_id=None)` and
  `python -m app.billing.generate [--date YYYY-MM-DD] [--academy ID]` (from `app/backend`; prints one summary line:
  fees looked at, created, already issued, skipped for a transfer, skipped for a replaced fee; exit 1 for a bad date or an
  out-of-date database). Each run bills only the period that **contains `today`** (this month for a monthly fee, this
  quarter for a quarterly one); it does not go back and fill earlier periods. Run it daily or at least once per period.
  The invoice: issue date = `today`, `due_date` = today + 14, currency and tax rate copied from the academy, one line
  `"<fee name>, Nov 2026"` (monthly) or `"<fee name>, Q4 2026"` (quarterly), tax once on the subtotal (`calc`).
  Suspended academies get nothing. An academy-wide fee counts an enrollment in any class (also a deactivated one).
  The transfer rule counts the old class's fee as covering when it is active and its class is active, or was already
  invoiced to the student for the period (so a deactivated old fee that was invoiced still covers it); the check is made
  per enrollment, and a student is billed unless every enrollment of the class in that period is covered. Two runs at
  the same moment: the unique key stops the second invoice and the loser counts it as "already issued" (a savepoint
  per invoice, no error). Real scheduling (cron or a task) is S2-25.

### 13.4 API shapes (Javeria). Fee structures and invoice list / detail **Built** Day 3; reminder **Built** Day 4
All `academy_admin`, own academy only; another academy's or an unknown id 404. **Money and tax rate in these replies are
strings with 2 decimals** (`"120.00"`); requests send a string or a number with at most 2 decimals.
- Fee object: `{ "id", "name", "class_id" (null = academy-wide), "class_name" (or null), "amount", "billing_cycle",
  "is_active" }`.
- `GET /api/admin/fee-structures` -> `{ "currency": "PKR", "tax_rate": "16.50", "fee_structures": [...] }` (screen 22;
  the tax rate is read only on screen 23).
- `POST /api/admin/fee-structures` `{ "name", "class_id" (null or left out = academy-wide), "amount",
  "billing_cycle" }` -> 201; `PUT /api/admin/fee-structures/{id}` same body -> 200;
  `POST /api/admin/fee-structures/{id}/deactivate` -> 200. No delete.
- Fee rules (Built): the list holds active and deactivated fees, by name. `name`: trimmed, 1 to 120. `amount`: above 0,
  at most 999999999.99; a third decimal is refused, not rounded. `billing_cycle` is required. PUT sends every field (a
  left-out `class_id` means academy-wide). Errors: 422 `validation_error`; 404 fee, or a class that is unknown or another
  academy's; 409 `class_inactive` (a new choice of a deactivated class; keeping the current one is allowed), 409
  `fee_exists` with `fields.name` (an active fee of the same name, ignoring capitals, for the same class, or both
  academy-wide), 409 `fee_inactive` (PUT on a deactivated fee; no reactivation), 409 `fee_in_use` with the changed
  field in `fields` (`class_id` or `billing_cycle` of a fee that has invoices; name and amount may always change).
  Deactivating again answers 200.
- Invoice object: `{ "id", "number": "INV-00012", "student": { "id", "full_name" }, "class_name", "description",
  "period_start", "period_end", "due_date", "currency", "subtotal", "tax_rate", "tax_amount", "total",
  "status": "paid|unpaid|overdue", "paid_at" (or null), "issued_at" }`. `class_name` is null for an academy-wide fee.
- `GET /api/admin/invoices[?status=&student_user_id=]` -> `{ "counts": { "paid", "unpaid", "overdue" },
  "invoices": [...] }`, newest period first (screens 24, 26). Counts ignore the status filter.
- `GET /api/admin/invoices/{id}` -> the object plus `"lines": [ { "description", "amount" } ]` and `"payments": [ { "id", "date", "gateway", "reference", "amount",
  "currency", "result": "pending|succeeded|failed", "failure_message", "completed_at" } ]` (**Built** Day 5, S2-15: every attempt,
  newest first, failed ones included; screen 25).
- Invoice rules (Built): `number` is `INV-` and the invoice id, padded to 5 digits (ids are shared by all academies, so
  one academy's numbers have gaps). `description` is the line descriptions joined with ", ". `class_name` is the fee's
  class as named today. Within a period the newest invoice comes first. The counts follow `student_user_id` and ignore
  `status`. `student_user_id` must be a student of the academy, deactivated included (else 404). An unknown `status` is
  422. "Today" is the server date. No paging.
- `POST /api/admin/invoices/{id}/reminder` -> 200 `{ "email_sent": true }`; 409 `invoice_paid`. **Built** Day 4: one email
  to the student (`kind` `invoice_reminder`: academy name, number, total with currency, due date, "is due on" or "was due
  on" when overdue, link to `/login`); `email_sent: false` when the email could not be sent (still 200, not retried; since Day 6 every press is
  recorded as a notification, section 18). Also 409 `student_inactive` (a deactivated student gets no email); 404 for an unknown or another
  academy's invoice. No limit on how often the button can be pressed.

## 14. Database and migrations (S2-16)
- Dev and tests: SQLite as before; `dev.cmd -Reset` rebuilds the file and stamps it with the newest migration.
- Any other database is built and changed only by Alembic: `python -m alembic upgrade head` (from `app/backend`) with
  `TUTOMAX_DATABASE_URL=postgresql://user:password@host:5432/name` (psycopg 3 is used).
- **Team rule from today:** a model change needs a migration in the same piece of work, else
  `tests/test_migrations.py` fails. Set `TUTOMAX_DATABASE_URL` to a **new empty** SQLite file (not the dev database,
  which `create_all` already brings up to the models), run `python -m alembic upgrade head`, then
  `python -m alembic revision --autogenerate -m "what changed"`, read the file, run the tests. One head only; a new
  required column needs a `server_default`; keep `table_kwargs={"sqlite_autoincrement": True}` if a migration rebuilds
  `users` in batch mode.
- **Not verified:** nothing has run against a real PostgreSQL server (none on this machine). Verified: upgrade,
  downgrade and model match on SQLite; PostgreSQL SQL generated offline. With a server:
  `TUTOMAX_TEST_DATABASE_URL=postgresql://.../tutomax_test python -m pytest -q` (the name must contain "test").

## 16. Paying an invoice in test mode (Javeria, S2-15, FR-4.4 to 4.6, 5.3, NFR-12, screens 48-51) - **Built** Day 5, FakeGateway only
Code in `app/payments/`: `gateway.py` (the `PaymentGateway` interface: `create_checkout`, `parse_webhook`; the rest of the
system knows only this), `fake.py` (FakeGateway, no keys, no network), `service.py`, `router.py`. Tables `payments` and
`payment_events` (migration 0004). The gateway is chosen by `TUTOMAX_PAYMENT_GATEWAY` (default `fake`); any other name
answers 503 `gateway_unavailable` until an adapter exists. **No real sandbox: Paddle keys do not exist yet.** Not for
production: FakeGateway accepts a test card from any logged-in payer.
- Who: `student` (own invoices) and `parent` (invoices of children linked in `parent_children`, 12.2). Another
  person's, another academy's or an unknown invoice is 404. Other roles 403, no session 401.
- `GET /api/me/invoices[?child_user_id=]` -> `{ "currency", "amount_owed": "1165.00", "invoices": [invoice object of 13.4 + "payable"] }`
  (screen 48). `amount_owed` adds unpaid and overdue totals. A `child_user_id` that is not linked: 404.
- `GET /api/me/invoices/{id}` -> invoice object, `payable`, `lines`, `payments` (attempts, newest first).
- `POST /api/me/invoices/{id}/payments` (screen 49) -> 201 `{ payment fields, "checkout" }`: `id, invoice_id, invoice_number,
  gateway, reference, amount, currency, status: "pending", failure_code, failure_message, created_at, completed_at`;
  `checkout` is `{ provider, reference, ...gateway data }` (fake: `charge_url`). The amount is the invoice total. The
  caller's own attempt still open (under 30 minutes) is returned again with 200 instead of a second one (a student and a
  parent each get their own, fixed Day 6; two requests at the same
  moment get the same attempt, unique index, migration 0007); an older one is closed as failed
  `expired`. 409 `invoice_paid`.
- `POST /api/payments/fake/{reference}/charge` `{ "card_number", "expiry": "MM/YY", "cvc" }` (fake gateway only, else 404; only
  the payer who started it) -> 200 the payment with `invoice_status`: `succeeded`, or `failed` with `failure_code` and
  `failure_message` (screens 50, 51). Test cards: 4242 4242 4242 4242 and 5555 5555 5555 4444 succeed; 4000 0000 0000
  0002 declined, ...9995 insufficient funds, ...0069 expired card, ...0127 wrong code; any other number "not a test card". A
  badly filled form: 422 with `fields`, the attempt stays open. 409 `payment_closed` once it finished, 409
  `invoice_paid` when another attempt paid the invoice meanwhile (nothing is charged). Retry = `POST
  .../payments` again (a new attempt; the failed one stays in the history).
- `GET /api/me/payments/{id}` -> the payment plus `invoice_status` (payer only, else 404).
- `POST /api/payments/webhook/{provider}` (no cookie): header `Tutomax-Signature: ts=<unix>;h1=<hmac-sha256 of "ts.body">`, JSON
  body `{ id, type: "payment.succeeded"|"payment.failed", reference, amount, currency, failure_code, failure_message }`. A bad or
  old (over 5 minutes) signature, unreadable body or unknown type: 400 (`invalid_signature`, `invalid_payload`,
  `unsupported_event`), nothing stored. Otherwise 200 `{ status: "applied"|"ignored"|"duplicate", outcome }`. The event id is
  stored once: a repeat changes nothing. **Only the webhook sets a payment succeeded or failed and `invoices.paid_at`.**
  Rules: a success with another amount or currency never pays (the attempt is closed as `amount_mismatch`); a failure
  after a success is ignored; a late success for an expired attempt is applied; a second success for an already paid
  invoice keeps the first `paid_at` and shows both payments (the academy refunds by hand, no refund feature).
- Limits: no real gateway; no receipt email; no refunds; invoices are paid whole, no part payments; the fake gateway's
  webhook secret is random per server process unless `TUTOMAX_FAKE_GATEWAY_SECRET` is set.

## 15. Terms and grades (S2-18, FR-3.2 to 3.5, UC-4, screens 38-40, 45)
Tables **Built** Day 3 (`from app.models import Term, GradeRecord, term_for_date`, migration 0002). Terms (15.2)
**Built** Day 3. The routes of 15.3 **Built** Day 6; of 15.4 the admin and tutor routes are built, the student and
parent routes are **To build** (shapes a proposal). Terms API: Abdul Rehman Javaid. Grade API:
Qurat ul Ain (proposed). Pages: Qurat ul Ain (tutor, admin), Maneeha (student, parent).

### 15.1 Tables
- `Term`: `id, academy_id, name (60, unique in the academy), start_date, end_date (inclusive), created_at`. Terms do
  not overlap (API rule). Attendance belongs to the term containing the session date:
  `term_for_date(db, academy_id, day)`.
- `GradeRecord`: `id, enrollment_id, term_id, title (60, default "Term grade", e.g. "Test 1"), score (0 to 100,
  2 decimals), remark (500, optional), recorded_by_user_id, created_at (= recorded_at)`.
- **Append only** (FR-3.4): a change adds a row. Current grade of (enrollment, term, title) = highest `id`.

### 15.2 Terms (**Built** Day 3, `app/terms/`)
- Term object: `{ "id", "name", "start_date", "end_date", "is_current" }` (`is_current`: contains the server date). In
  Python: `app.terms.service.term_payload(term, today)`.
- `GET /api/terms` (academy_admin, tutor, student, parent) -> `{ "terms": [...] }`, newest first, own academy. Platform
  Admin 403.
- `POST /api/admin/terms` `{ "name", "start_date", "end_date" }` -> 201 the object. `name` trimmed, 1 to 60, unique in
  the academy ignoring capitals; dates `YYYY-MM-DD`, 2000 to 2100, both required. 422 `validation_error` (also on
  `end_date` before `start_date`); 409 `term_exists` (`fields.name`); 409 `term_overlap` (`fields.start_date`, the
  message names the other term). A term may start the day after another ends.
- `PUT /api/admin/terms/{id}` (**Built** Day 8, `app/admin/terms.py`) same body and rules as create, the term itself
  excluded from the name and overlap checks; 200 the object; 404 for an unknown or another academy's term. Grades and
  attendance point at a term by id, so a rename or a move loses nothing. Page `/admin/terms` (Qurat ul Ain, Day 8).
- Not built: deleting a term.
  Seed (`python -m app.seed`) now creates "Previous Term" and "Current Term" for Bright Minds Academy and "Current Term"
  for Northside Tutors; a real academy starts with none and gets them only through the API until the page exists.

### 15.3 Tutor (screens 38, 39) - API **Built** Day 6 (Qurat ul Ain, `app/teacher_grades.py`); page `/teacher/grades` **Built** Day 8
Own classes only: another tutor's class of the academy 403 `forbidden`, another academy's or unknown 404 (FR-3.3).
- `GET /api/tutor/classes` -> `{ "classes": [ { "id", "name", "subject", "code", "is_active" } ] }`.
- `GET /api/tutor/classes/{class_id}/grades?term_id=&title=` -> `{ "class_id", "class_name",
  "term": { term object }, "title", "titles": [ "Term grade", "Test 1" ], "students": [ { "enrollment_id",
  "student_id", "name", "grade": { "score", "remark", "recorded_at" } | null } ] }`. Students whose enrollment overlaps
  the term. Without `title`: "Term grade".
- `PUT /api/tutor/classes/{class_id}/grades` `{ "term_id", "title", "records": [ { "enrollment_id", "score",
  "remark" } ] }` -> 200, same shape as GET. Rows left out are untouched; a row equal to the current grade adds nothing.
  `score` is a number in requests and replies.
- Errors, **nothing saved**: 422 `invalid_score` with `"rows": [ { "enrollment_id", "name",
  "message": "Score must be between 0 and 100." } ]` (screen 39); 422 `invalid_student` (enrollment not in this class
  and term); 422 `validation_error`; 409 `class_inactive`.
- Details fixed when it was built: `rows` sits inside `error`; a score with more than 2 decimals is also `invalid_score`
  ("Use at most 2 decimals."); a score that is text, true/false, missing, NaN or Infinity is `validation_error`. `term_id`
  is required (422), an unknown or another academy's term 404. `title` is trimmed, empty means "Term grade", at most 60;
  other capitals mean the existing title and its spelling is kept. `titles` is "Term grade" first, then first-used order.
  `remark` is trimmed, empty means null, at most 500; a changed remark alone adds a row. 1 to 500 records, no enrollment
  twice. `GET /api/tutor/classes` lists active and deactivated classes by name.

### 15.4 History (FR-3.5, screens 40, 45)
**Built** Day 5: `GET /api/admin/grades` and the shared reader `app.grades.history.grade_history(db, student,
class_ids=None)` (Abdul Rehman Javaid); the tutor route is **Built** Day 6 (it passes the ids of the tutor's own
classes); the student and parent routes are **To build** and can call the same reader. Details fixed when it was built: `score` is a number (as in 15.3);
`recorded_by` is the full name of the user who saved the row; `recorded_at` is an ISO date and time. One reply shape: `{ "student": { "id", "full_name" }, "grades": [ { "id", "term": { "id", "name" }, "class_id",
"class_name", "subject", "title", "score", "remark", "recorded_at", "recorded_by" } ] }`, newest term first, then newest
row first; every row, older values included.
- `GET /api/tutor/students/{id}/grades` (**Built** Day 6; only rows of the tutor's own classes; 403 if the student is in none of them;
  unknown id, not a student or another academy 404).
- `GET /api/admin/grades?student_user_id=` (own academy; **Built** Day 5). `student_user_id` is required (422
  `validation_error` if missing, not a number, or outside 1 to 2147483647). 404 `not_found` for an unknown id, a user who
  is not a student, or another academy's student. A deactivated student's history stays readable. Academy Admin only
  (tutor and student 403, no session 401). A student with no grades gets `"grades": []`.
- `GET /api/student/grades` (the signed-in student; **Built** Day 8 in `app/student/router.py`, same reply shape, student only, page `/home/grades`).
- `GET /api/parent/children/{id}/grades` (linked children only; needs the parent-child link of S2-08).

## 17. Reports (Abdul Rehman Javaid API, Qurat ul Ain pages, S2-12, FR-7.1 to 7.4, screens 27 to 31) - API **Built** Day 6
Cut by the Product Owner (Day 5): **attendance and revenue only, CSV only, no PDF, no grades report** (a grades report can
call `app.grades.history.grade_history` later). Code in `app/reports/`. Academy Admin only, own academy only (tutor and
student 403, no session 401). Query parameters, the same for both reports:
- `scope`: `academy` (default; rows are classes), `class` (needs `class_id`; rows are students), `student` (needs
  `student_user_id`; rows are classes). A class or student of another academy, an unknown id, or a user who is not a
  student is 404 `not_found`; a missing `class_id` or `student_user_id` for its scope is 422 with `fields`.
- `period`: `monthly` (default; the calendar month containing `start_date`), `quarterly` (the calendar quarter from
  January containing it) or `custom` (`start_date` to `end_date`, both inclusive, at most 366 days; `end_date` required,
  not before `start_date`). `start_date` is always required (`YYYY-MM-DD`). Errors 422 `validation_error` with `fields`.
- `format`: `json` (default) or `csv` (`text/csv`, `Content-Disposition: attachment`, a file name like
  `revenue-report-2026-11-01-to-2026-11-30.csv`; row 1 describes the report, row 2 is the header, then the rows and a
  `Total` row; UTF-8 starting with a byte order mark, so Excel shows accented and Urdu names; a cell that starts with `=`, `+`, `-` or `@` gets a leading quote so a spreadsheet does not run it).
- `GET /api/admin/reports/attendance` -> `{ "type", "scope", "period_start", "period_end", "row_label" ("Class" or
  "Student"), "rows": [ { "label", "sessions", "present", "absent", "present_percent", "absent_percent" } ], "total":
  { same keys, "label": "Total" }, "empty": bool }`. Counts marks on sessions that are scheduled (not cancelled), dated in
  the period and not after today; `sessions` = sessions with at least one mark in that row; percentages are strings with
  2 decimals of the marks, `null` when there are none. Screen 31 (empty result) is `"empty": true`.
- `GET /api/admin/reports/revenue` -> `{ "type", "scope", "period_start", "period_end", "row_label", "currency", "rows":
  [ { "label", "invoices", "billed", "paid_invoices", "collected", "outstanding", "overdue" } ], "total", "empty" }`.
  Amounts are strings with 2 decimals and include tax. `billed` and `invoices`: invoices **issued** in the period;
  `collected` and `paid_invoices`: invoices **paid** in the period (whenever issued); `outstanding`: of the billed ones, not
  paid yet; `overdue`: of those, past the due date today. A class row is the fee's class; academy-wide fees are one row
  "Academy-wide fees". The dashboard's `revenue_mtd` is the same as `collected` for this month.
- Limits: dates are UTC days; rows are read and added up in the server (fine for one academy, no paging); no grades report,
  no PDF; pages **Built** Day 6
  (Qurat ul Ain, `src/admin/Reports.tsx`: `/admin/reports`, `/admin/reports/attendance`, `/admin/reports/revenue`;
  screens 27, 28, 30 without the charts, 31; screen 29, grades, not built).

## 18. Notifications (Javeria, S2-19 reduced, FR-6.1, 6.2, 6.5, UC-7) - **Built** Day 6, email only; Day 8 additions (admin view, retry, report-ready) are in section 22
Reduced by the Product Owner (Day 5): **attendance alert and fee reminder by email only.** Not built: a second channel
(FR-6.4), retry (NFR-6), the admin view of the delivery status (the visible half of FR-6.5, screen 32), the
"new report" notice (FR-6.3), screens 52 and 53. Code in `app/notifications/`; table `notifications` (migration 0006).
- **How it runs:** `python -m app.notifications.send [--date YYYY-MM-DD] [--academy ID]` from `app/backend`, scheduled
  from outside like invoice generation (there is no scheduler code). Run it often for alerts (for example every hour)
  and at least daily for reminders; each automatic message goes once per person, so extra runs are harmless. The
  attendance submit sends nothing itself. Prints one summary line; exit 0, 1 (bad date, out-of-date database), 2 (at
  least one email could not be sent).
- **Who:** the student and every active parent linked in `parent_children` (same academy). Nothing about a deactivated
  student or in a suspended academy.
- **Absence alert** (`attendance_absent`, email kind `attendance_alert`): a mark that is `absent` at the time of the run,
  on a scheduled session dated within the last 7 days, today included. Once per person, session and student: a mark
  corrected before the run sends nothing; a correction after the alert sends no second message.
- **Fee reminder** (email kind `invoice_reminder`, the text of 13.4; a parent's mail names the student): `fee_due_soon`
  once for an unpaid invoice due today or within 3 days; `fee_overdue` once when it is past the due date. The admin's
  button (13.4) is recorded as `fee_reminder_manual`, every press, to the student only, and does not use up the
  automatic ones.
- **Record:** `id, academy_id, user_id, event_type, channel ("email"), status ("pending"|"sent"|"failed"), reference,
  once_key, created_at, sent_at`. `sent` means the email backend accepted it, not that it reached an inbox. The row is
  committed as `pending` before sending, so two runs cannot both send. `failed` and a `pending` left by an interrupted
  run are never sent again.
- Limits: console outbox only (no real email, S2-20); SQLite only; no unsubscribe or preference; no limit on how many
  mails one run sends.

## 19. Student dashboard (Qurat ul Ain, S2-11, FR-5.2, 5.4, 5.5, screens 43, 44, 46, 47) - **Built** Day 7
Shape proposed by Maneeha (her Day 5 page, `src/student/`), built as proposed with one added key (`history[].term_name`).
Code in `app/student/`. No table, no migration.
`GET /api/student/dashboard`: the signed-in **student** only, own rows only (there is no id parameter). Parent, tutor,
academy admin and Platform Admin 403 `forbidden`, a pending account 403 `account_pending`, no session 401.
```
{ "student": { "id", "full_name" },
  "attendance": { "present", "absent", "percent": 92 | null },
  "history": [ { "date", "class_name", "status": "present" | "absent", "term_name": "Term 1" | null } ],
  "upcoming": [ { "date", "start": "09:00", "end": "10:00", "class_name", "room": "Room 2" | null } ],
  "amount_due": { "amount": "5243.08", "currency": "PKR", "unpaid_invoices": 2 },
  "latest_grade": { "score": 78.5, "class_name", "term_name" } | null,
  "enrollments": [ { "id", "class_name", "subject", "start_date", "end_date": null, "status": "Active" | "Ended" | "Upcoming" } ] }
```
- `history`: every mark of the student on a session that is not cancelled and not after today, ended enrollments and
  deactivated classes included (read-only, FR-5.5), newest first, no paging. `term_name` is the academy term that
  contains the session date. `attendance` counts exactly these rows; `percent` is present of all marks as a whole number,
  half up; `null` without marks.
- `upcoming`: scheduled sessions from today to 13 days ahead (the times of today are not compared) of active classes,
  only dates inside one of the student's enrollments (so nothing after an end date, FR-5.5), soonest first.
- `amount_due`: the unpaid and overdue invoices, the same sum as `amount_owed` of `GET /api/me/invoices` (16).
- `latest_grade`: the grade row saved last for this student (highest id), whatever its term or title; `score` is a number.
- `enrollments`: all of them, newest start date first; `status` is derived from the dates and the server date.
- Not built: a student grades list (`GET /api/student/grades` of 15.4), choosing a term, anything for a parent (S2-17, cut).

## 20. Parent links and the parent dashboard (Javeria API, Maneeha page, S2-08 links, S2-17, FR-1.3, 5.1, 5.4, 5.5) - **Built** Day 8
Code in `app/parent/` (no new table: `parent_children`, migration 0004). Two parts. **Maneeha builds the parent page against
20.2 and 20.3; the admin link screen (a block on Users & Invitations, Qurat ul Ain) against 20.1.**

### 20.1 Academy Admin: link a parent to a child (own academy only; tutor, parent, student 403; no session 401)
**Page built** Day 8 round 2 (Qurat ul Ain): block "Link a parent to a child" on `/admin/users` (`src/admin/ParentLinks.tsx`); it uses `GET /api/admin/students` for the child list. Run in a browser at 1280, 768 and 360 px against these routes, no change to the shapes.
The invitation of a parent with `child_user_id` (3.1, 12.2) still works; these routes link a parent who **already has an account**
and list or remove links of both kinds.
- `GET /api/admin/parents` -> `{ "parents": [ { "id", "full_name", "email", "children": [ { "id", "full_name" } ] } ] }`:
  active parents of the academy, by name. For the "choose a parent" list.
- `GET /api/admin/parent-links` -> `{ "links": [ { "id", "parent": { "id", "full_name", "email" }, "child": { "id", "full_name",
  "email" }, "created_at" } ] }`, by parent name then child name. Both people must be active and of the academy.
- `POST /api/admin/parent-links` `{ "parent_user_id": 7, "child_user_id": 9 }` -> 201 one link object (as above). 404
  `not_found` ("We could not find that parent." / "that student."): unknown id, other academy, wrong role, deactivated or pending
  account. 409 `already_linked` ("This parent is already linked to this student."). 422 for a missing or non-integer id. A parent may
  have several children, a child several parents.
- `DELETE /api/admin/parent-links/{id}` -> 204. 404 for an unknown id or a link of another academy. It removes the link only; the
  parent loses sight of the child at once, nothing else changes (invoices already sent stay in the child's record).

### 20.2 Parent: the children for the selector
`GET /api/parent/children` (**parent only**; student, tutor, admins 403 `forbidden`, pending 403 `account_pending`, no session
401) -> `{ "children": [ { "id": 9, "full_name": "Zain Malik", "class_names": ["Math 101", "Chem 2"] } ] }`, by name. Only
linked, active students of the parent's own academy; `class_names` are the child's classes that are active today (may be empty).
No children linked: `{ "children": [] }` (the page shows "No child is linked to your account yet. Ask your academy.").

### 20.3 Parent: one child's dashboard
`GET /api/parent/children/{child_id}/dashboard` (**parent only**) -> the object of contract 19 for that child (`student`,
`attendance`, `history`, `upcoming`, `enrollments`, `amount_due`, `latest_grade`, same rules, ended enrollments keep their
history, nothing upcoming after an end date) **plus**
`"grades": [ { "score": 78.5, "title": "Term grade", "class_name", "term_name", "remark": null, "recorded_at" } ]`: the current
grade of every (enrollment, term, title), that is the row saved last, newest first, no paging (FR-5.1, 3.5; screen 45).
A child who is not linked to this parent, is of another academy, is deactivated or is not a student: 404 `not_found` ("We could
not find that child."), the same answer for every case so it tells nothing. `child_id` must be an integer (422).
- Fees: use `GET /api/me/invoices?child_user_id=<child id>` and the payment routes of section 16; `amount_due` here is the same sum.
- Page: wireframes 43 to 47 and 48: "Hi, <parent first name>", the selector (buttons, one pressed; with one child no selector is
  needed but the name stays visible), cards Attendance %, Latest Grade, Next Class (first of `upcoming`), Amount Due; below, the
  history table, grades table and upcoming list. Remember the chosen child (a query parameter `?child=9` is enough) so a reload
  stays on it. Switching must never show the previous child's numbers while loading.
- Not built: notification preferences, a "Alerts" list for parents (screen 52; the notification rows of a parent are readable
  through no route yet).

## 21. Emails you can see: the outbox page and the email status (Javeria, S2-20 support, FR-6.4) - **Built** Day 8
Real delivery needs the owner's Brevo key (`docs/email-delivery.md`). Until then every message is a file in the outbox
(`TUTOMAX_OUTBOX_DIR`, default `app/backend/outbox`) and **this route shows them**, so a demo can show every email: sign-up code,
invitation, reset, approval, rejection, payment receipt, fee reminder, absence alert.
`GET /api/email/outbox?kind=&to=&limit=50&offset=0` - **Academy Admin and Platform Admin only** (others 403, no session 401).
```
{ "backend": "console" | "brevo", "enabled": true, "note": null,
  "brevo": { "key_set": false, "sender_set": false },
  "total": 12, "kinds": ["otp", "invite", ...],
  "messages": [ { "id", "created_at", "kind", "kind_label": "Sign-up code", "to", "subject", "body_text",
                  "links": [ { "url": "http://localhost:5173/invite/accept?token=...", "path": "/invite/accept" } ] } ] }
```
- Newest first. `kind` filter is exact, `to` is a case-insensitive part of the address; `limit` 1 to 200.
- **Only with `EMAIL_BACKEND=console`.** With `brevo` the answer is `enabled: false`, `messages: []`, `note` explains that mail is
  delivered by Brevo and the outbox is not written. `brevo.key_set` and `sender_set` are booleans, never the values.
- **Academy Admin sees only mail for people of the academy**: an address of one of its users, of one of its invitations, or a
  message tagged with its academy id (the rejection mail, whose person no longer exists). Mail to other Academy Admins and to
  Platform Admins is left out, except the admin's own. **Platform Admin sees everything.** The body contains one-time links and
  codes on purpose (that is the demo); this is why the route is off for a real mail backend.
- A message that is not valid JSON or has no `to` is skipped. Reads at most the newest 500 files.
- Page: `src/admin/Notifications.tsx`, tab "Email preview" (Academy Admin). A Platform Admin page may reuse the same call.

## 22. Notifications: status, retry, report-ready (Javeria, S2-19, FR-6.3, 6.5, NFR-6, screen 32) - **Built** Day 8
Adds to section 18. Migration 0008: `notifications.attempts` (int, 1 after the first send), `last_attempt_at`, `last_error`
(a short code, never an address or body: `email_error` or `cannot_build`).
- **Admin view:** `GET /api/admin/notifications?status=&event_type=&limit=50&offset=0` (Academy Admin, own academy):
  `{ "total", "counts": { "sent", "failed", "pending" }, "event_types": [ { "value", "label" } ], "notifications": [ { "id",
  "event_type", "event_label": "Absence alert", "channel": "email", "status", "recipient": { "id", "full_name", "email" },
  "reference", "attempts", "last_error", "created_at", "sent_at", "last_attempt_at", "can_retry": bool } ] }`, newest first.
  `status` is `sent`, `failed` or `pending`; wrong values 422. `sent` means the mail backend accepted it (screen 32 says
  "Delivered"; the page should say "Sent", we cannot know the inbox).
- **Retry:** `POST /api/admin/notifications/{id}/retry` -> 200 the row after the attempt. Only `failed`, or `pending` for more than
  30 minutes (an interrupted run): otherwise 409 `not_retryable`. Another academy or unknown: 404. 409 `cannot_build` if what the
  message was about no longer exists (invoice, mark). Counts as an attempt. A second press while it works cannot send twice.
- **Automatic retry:** `python -m app.notifications.send` also retries `failed` rows and stuck `pending` rows whose last attempt
  was more than 15 minutes ago, up to 3 attempts in total, and prints `retried N`. Exit 2 if something still failed after the run.
- **Report ready (FR-6.3):** (a) automatic, in the same command: when it runs on the 1st to the 7th of a month, once per academy and month,
  every active Academy Admin gets "Your <month> reports are ready" with a link to `/admin/reports` (`event_type`
  `report_ready`, reference `report:YYYY-MM`). (b) `POST /api/admin/notifications/report-ready` `{ "report_type":
  "attendance" | "revenue", "start_date", "end_date" }` mails the signed-in admin the link to that report (`/admin/reports/<type>`)
  -> 201 `{ "email_sent": true, "notification_id": 5 }` (`report_ready_manual`, every press). 422 for wrong type or dates.
- Limits: email only (no second channel, FR-6.4 stays open); one try per send from the HTTP routes; no per-user preferences.

## 23. In-app alerts: the signed-in person's own notifications (Javeria, S2-19, FR-6.1, 6.2, 6.3, screens 52 and 53) - **Built** Day 8 round 2
Written before the code so the Alerts page (Maneeha) can be built against it. Any signed-in, non-pending role may call it (student, parent, tutor,
Academy Admin; Platform Admin gets an empty list because it has no academy messages). Every route answers only about the caller's own rows:
another person's id is 404 `not_found`, same text as an id that does not exist. Signed out 401, pending account 403 `account_pending`.
Migration **0011**: `notifications.read_at` (nullable datetime; null = unread).
- **What is listed:** the notifications of section 18 and 22 that were **sent** (the mail backend accepted them). `failed` and `pending` rows are not
  shown to their owner (screen 52 says "Delivered"; we say `sent`, the page may print "Sent"). The in-app list is the same record as the email, one
  row per message, nothing is created twice.
- `GET /api/me/notifications[?unread_only=true&limit=20&offset=0]` (`limit` 1 to 100) -> `{ "total": n, "unread": n, "notifications": [ { "id",
  "event_type", "label": "Fee due soon", "message": "Invoice INV-00012 (USD 120.00) is due on 2026-12-10.", "link": "/home/fees" | "/home" |
  "/admin/reports" | null, "status": "sent", "created_at", "sent_at", "read": bool, "read_at": null | "<iso>" } ] }`, newest first. `total` and
  `unread` count all rows of the person (`total` follows `unread_only`). Empty list: `{ "total": 0, "unread": 0, "notifications": [] }` (screen 53, NO ALERTS YET).
  `message` is built from the stored reference when asked, never contains an address, and falls back to the label when what it was about was removed.
- `GET /api/me/notifications/unread-count` -> `{ "unread": n }` (for a badge on the Alerts menu).
- `POST /api/me/notifications/{id}/read` -> 200 the row (as above, `read: true`). Idempotent: a second press keeps the first `read_at`.
- `POST /api/me/notifications/read-all` -> 200 `{ "marked": n }` (n rows that were unread; 0 is fine).
- Errors: id below 1 or above the maximum 422 `validation_error`; unknown or other person's id 404 `not_found`.
- Limits: reading is stored on the same row for all channels (email only today); no delete; no push or live update (the page reloads or polls the count).

## 24. Academy settings and the audit trail (Abdul Rehman Javaid API, Qurat ul Ain's admin area hosts the page, S2-21, S2-23, FR-8.3, FR-8.4, NFR-11, UC-9) - **Built** Day 8
Academy Admin only, own academy only (other roles 403, signed out 401). Migration 0009: `audit_log` and `academies.timezone`.
- `GET /api/admin/academy/settings` -> `{ "name", "currency", "tax_rate" (number), "timezone", "idle_timeout_minutes", "academy_code" }`.
- `PUT /api/admin/academy/settings` with any of `name`, `currency` (3 letters), `tax_rate` (0 to 100, 2 decimals), `timezone` (an IANA
  name such as `Asia/Karachi`; `Mars/Base` is 422), `idle_timeout_minutes` (5 to 480). Only what is sent changes; an empty body or an
  unknown key is 422; a name another academy already has is 409 `academy_exists` with `fields.name`. Returns the same object as GET.
  Invoices already issued keep the currency and tax rate they were issued with.
- **What is recorded:** every create or change of a fee structure (`POST/PUT /api/admin/fee-structures`, `.../deactivate`), every change of
  the academy's name, currency, tax rate, time zone, session timeout or academy code (the code's value is never written, only
  that it changed), and a suspension or reactivation by the Platform Admin. It is written by a listener on the database session,
  in the same transaction as the change: a refused or rolled-back change leaves no entry, a committed change always has one, and a save
  that changes nothing writes nothing. A change made with nobody signed in (seed, setup command, scripts) is not recorded.
- `GET /api/admin/audit[?q=&entity_type=fee_structure|academy_setting&action=created|updated|deactivated|suspended|reactivated&start_date=&end_date=&limit=50&offset=0]`
  -> `{ "total", "limit", "offset", "timezone", "entries": [ { "id", "created_at", "actor": { "id", "name", "role" }, "entity_type",
  "entity_id", "entity_label", "action", "summary", "changes": [ { "field", "old", "new" } ] } ] }`, newest first. `q` matches the summary,
  the fee or setting name, the person's name and the field names, ignoring case (`%` and `_` are ordinary characters). `start_date` and
  `end_date` are calendar days at the academy (its time zone), both included. `limit` is at most 200.
  Money in `old` and `new` is text with 2 decimals; a missing value is null.
- **Cannot be edited or deleted:** there is no such route (PUT, PATCH, DELETE answer 404 or 405); the ORM raises on an update or delete of a row;
  the database refuses UPDATE and DELETE (and TRUNCATE on PostgreSQL) with triggers. The person is kept as a copy (name, role) and an id with no
  foreign key, so changing or removing the account later does not alter the entry.
- **Academy time zone (S2-23):** `academies.timezone`, default `Asia/Karachi`. "Today" in the admin, billing, payment, student, parent,
  terms, reports, tutor schedule, dashboard, attendance (is a session "in the future") and tutor grades routes is the date at the academy
  (`app.core.timezone.today_for`), not the server's date; the demo `?today=` still wins in demo mode. Not yet applied: invoice generation and the
  notification command (they run from a schedule and use the server date: run them at 02:00 UTC, which is 07:00 in Karachi), the "today"
  inside the invitation and class-schedule services, and the wording of times in emails.
- Page: `src/admin/AuditTrail.tsx` at `/admin/audit` ("Settings & Audit Trail").

## 25. Platform Admin: users and system health (Abdul Rehman Javaid, S2-22, FR-8.1, FR-8.2) - **Built** Day 8
Platform Admin only (every other role 403, signed out 401).
- `GET /api/platform/users[?q=&role=&academy_id=&status=active|pending|deactivated&limit=50&offset=0]` -> `{ "total", "limit", "offset",
  "users": [ { "id", "full_name", "email", "role", "status": "active|pending", "is_active", "email_verified", "academy_id", "academy_name",
  "last_login_at", "created_at" } ] }`, ordered by id, `limit` at most 200. `q` matches name or email, ignoring case. No password hash,
  token or code is ever in the answer. Read only: there is no route that changes a user from here.
- `GET /api/platform/health` -> `{ "status": "ok|attention", "checked_at", "version", "checks": [ { "name", "ok", "detail" } ],
  "counts": { "academies_active", "academies_suspended", "users", "users_pending", "users_deactivated", "logins_last_24h",
  "locked_addresses", "notifications_failed", "notifications_pending", "invoices_unpaid", "payments_failed_24h" },
  "users_by_role": { "<role>": n } }`. Checks: `database`, `migrations` (the database version against the code's newest), `secret_key`,
  `demo_mode`, `secure_cookie`, `email` (console means no email is sent), `payments` (fake means no real money). Counts and yes/no only:
  no key, password or address is returned. `status` is `attention` when any check is not ok (so a development copy always says so).
- Pages: `src/platform/Users.tsx` (`/platform/users`) and `src/platform/Health.tsx` (`/platform/health`).
- Production switch (S2-25): with `TUTOMAX_ENV=production` the API refuses to start unless the secret key is 32 or more characters and not the
  development key, the demo clock is off, `TUTOMAX_COOKIE_SECURE=1`, `TUTOMAX_FRONTEND_URL` starts with `https://` and the per-IP limits are on.
  With `TUTOMAX_STATIC_DIR` set the API also serves the built pages (any path that is not a file answers `index.html`; an unknown `/api/...` path stays a
  JSON 404).

## Changelog
- **v0.20 (Sprint 2 Day 8 round 2, Abdul Rehman Javaid), additive:** `PUT /api/tutor/sessions/{id}/attendance` records may carry `was` (`present`, `absent` or null: the mark the page loaded). If it is sent and the stored mark is different from it and from the new value, the whole save is refused: 409 `attendance_changed` (`fields.records` names the students; "Reload the page..."). Without `was` nothing changes (last write wins). `GET/HEAD /api/health` and the built pages answer HEAD. The invoice and notification commands without `--date` use each academy's time zone. No model change, no migration.
- **v0.19 (Sprint 2 Day 8 round 2, Javeria), additive:** new section 23, in-app alerts for screens 52 and 53: `GET /api/me/notifications`, `GET /api/me/notifications/unread-count`, `POST /api/me/notifications/{id}/read`, `POST /api/me/notifications/read-all`. Migration **0011** (`notifications.read_at`). Run `alembic upgrade head` or reset the dev database.
- **v0.17 (Sprint 2 Day 8, Qurat ul Ain), additive:** `PUT /api/admin/terms/{id}` (15.2); `GET /api/admin/students/{id}` and `POST /api/admin/students/{id}/leave` (new 12.6); `GET /api/student/grades` (15.4); 12.5 now states the built decision (leave, then a new invitation to another email). Pages: terms, admin grade history, student detail (screen 21), enrollment filters, tutor grade entry and history, student grades. No model change, no migration.
- **v0.17 (Sprint 2 Day 8, Javeria), additive:** new sections 20 (parent links `/api/admin/parents`, `/api/admin/parent-links`; parent API `/api/parent/children`, `/api/parent/children/{id}/dashboard`), 21 (`GET /api/email/outbox`, the demo way to see every email) and 22 (admin notification list, retry, report-ready, automatic retry). Migration 0008 (notifications: attempts, last_attempt_at, last_error) and migration 0010 (`rate_hits`: the per-IP and sign-up notice limits are persistent; 0009 is Abdul Rehman Javaid's audit log). Section 18 header updated. Reset dev databases or run `alembic upgrade head`.
- **v0.16 (Sprint 2 Day 7, Qurat ul Ain), additive:** new section 19, `GET /api/student/dashboard` (`app/student/`). 17:
  the CSV now starts with a UTF-8 byte order mark so Excel reads accented and Urdu names. No model change, no migration.
- **v0.15 (Sprint 2 Day 6, Qurat ul Ain), additive:** 15.3 tutor grade entry and the tutor history route of 15.4 built
  (`app/teacher_grades.py`, 33 tests). No model change, no migration. Report pages built on section 17.
- **Sprint 2 Day 6 (Javeria):** new section 18, notifications (absence alerts, automatic fee reminders, delivery status;
  command, no route); migration **0006** `notifications`; 13.4 reminder is now recorded. Section 5, no shape change:
  forgot-password does the account lookup and the email after the 202 has gone out (S2-23).
  Section 16, fix: an open payment attempt belongs to the person who started it; the fake card form answers 409
  `invoice_paid` for an invoice paid meanwhile; two simultaneous starts give one attempt (migration **0007**).
- **v0.14 (Sprint 2 Day 6, Abdul Rehman Javaid), additive:** new section 17, attendance and revenue reports with CSV
  (`app/reports/`, 9 tests). No model change, no migration.
- **Day 5 (Javeria):** 12.2 `class_id` and `child_user_id` built, 3.3 answer key `link_applied`, 13.4 `payments` filled, new section 16 (payments, FakeGateway, webhook).
- **Sprint 2 Day 5 (Qurat ul Ain), additive:** 12.1 dashboard gains `currency`, `revenue_mtd`, `overdue_invoices`; pages of 13.4 built (screens 22 to 25). No migration.
- **v0.13 (Sprint 2 Day 5, Abdul Rehman Javaid), additive:** 15.4 `GET /api/admin/grades` built (`app/grades/`, 13 tests)
  with the shared reader for the other history routes. Migration **0004** (Javeria, checked by me: one head, upgrade,
  `alembic check` clean, downgrade to base, named foreign keys): `parent_children`, `invitations.class_id` and
  `invitations.child_user_id` (12.2), `payments` and `payment_events` (S2-15, Javeria's section when she writes it).
  Dev databases: `.\dev.cmd -Reset`. Second-person run of 13.3 and 13.4 with real rows (generation, `fee_in_use`, list,
  detail, reminder): 61 of 61 checks, no shape or rule changed; details in my Day 5 worklog.
- **v0.13 (Sprint 2 Day 5, Abdul Rehman Javaid), S2-23 first slice:** the login lockout is stored in the database (2.1);
  new table `login_failures`, migration **0005** (one head, `alembic check` clean). Same answers as before.
- **Sprint 2 Day 4 (Qurat ul Ain), no shape change:** pages built for tutor subjects, the weekly schedule and
  enrollment (12.3, 12.4); seed terms (15.2). No migration.
- **Sprint 2 Day 4 (Javeria), additive:** 13.3 generation built (function and command, rules as decided by the PO,
  details of the current-period run written down); 13.4 reminder built (+ 409 `student_inactive`); 12.2 list and resend of
  invitations built (`class_id` and `child_user_id` still To build); 3.1 open Academy Admin invitation is 409
  `email_exists`; 5 no reset link for an unfinished sign-up (PO decision 6). No model change, no migration.
- **Sprint 2 Day 4 (Abdul Rehman Javaid), no shape changed:** the onboarding chain (9, 3, 10, 11, 12.1, 12.3, 12.4, 13.4)
  was run on an empty database with no seed, by API; 9.1 got a note on empty databases. Second-person runs of 12.3
  (tutor subjects, weekly schedule) and 13.4 (fee structures, invoice list) found every documented rule as written.
  Still **not built** as of today: 12.2 list and resend of invitations (`class_id`, `child_user_id`), 13.3 generation,
  15.3 and 15.4 (the reminder route of 13.4 appeared during Day 4, Javeria's file, not run by me).
- **v0.12 (Sprint 2 Day 3, Qurat ul Ain):** 12.3 tutor subjects and weekly schedule built (new table, migration 0003:
  run `.\dev.cmd -Reset` once), class pages built; 13.3 generation rules decided by the Product Owner (no part periods;
  a transfer is not charged twice, which replaces the earlier proposal; a replacement fee does not charge an invoiced
  period again).
- **v0.11 (Sprint 2 Day 3, Javeria):** section 11 API built (shapes unchanged); 13.4 fee structure and invoice list /
  detail APIs built, with their rules and the codes `fee_exists`, `fee_inactive`, `fee_in_use`. No model change.
- **v0.10 (Sprint 2 Day 3, Abdul Rehman Javaid):** `email_sent` and failed-email rules written down (3.1, 3.3, 4, 5;
  built by Javeria Day 2); 9.5 frontend marked Built; section 11 suggested folder; section 13 rewritten with the
  built tables, calc signatures and proposed billing shapes; new section 15 (terms and grades). Migration 0002: new
  tables only. Later the same day: `billing.calc` (13.2) and the terms API (15.2) built; 9.2 and 9.6 changed after
  Javeria's findings (open invitation 409; a failed admin invite resend keeps the older link).
- **v0.9 (Sprint 2 Day 2, Qurat ul Ain):** 12.1 dashboard built; 12.3 classes and tutor assignment built, with the
  validation details. No model change.
- **v0.8 (Sprint 2 Day 2, Abdul Rehman Javaid):** user ids never reused (2.5); **behaviour change:** an unverified
  sign-up answers 401 at login (2.1, 10.1); 403 `academy_suspended` (error table, 2.1, 2.3, 3.2, 3.3, 9.5); academy
  detail, suspend, reactivate, admin invite resend and platform pages built (9.4 to 9.6); 2.7, 3.3, 10 marked Built,
  with the replaced sign-up, notice cap and not-JSON rules; open questions 4 and 5 and the 12.1 definitions recorded;
  section 11 shapes fixed; 12.3 class shapes proposed, 12.4 enrollment and transfer built, 12.5 cross-academy design;
  13 billing split; 14 migrations. Reset dev databases.
- **v0.7 (Sprint 2 Day 1, Abdul Rehman Javaid):** accounts rule amended for CR-01; user `status` in every user object
  (additive); 2.7 pending users (403 `account_pending`, no academy detail); model fields `Academy.join_code`, `currency`,
  `tax_rate`, `User.status`, `linkedin_url` (reset dev databases); sections 9 (platform: 9.1 to 9.3 built), 10 (tutor
  sign-up), 11 (join requests), 12 (admin outline); 3.3 gains `linkedin_url`.
- Day 9 (Javeria, docs only, no behaviour change): invitation edge cases written down (roles, platform admin gets 403, name rules, case); resend 429 wording made consistent (only the per-IP limit); 429 UI texts confirmed in a real browser. Final behaviour of sections 3 to 5 re-checked against a live server (8013).
- v0.6 (Day 6, Abdul Rehman Javaid): password rule also has a maximum of 128 characters (422 `Must be at most 128 characters.` on set-password and reset; login is unchanged). `TUTOMAX_OUTBOX_DIR` is now a setting in `core/config.py` (used by the console email backend). New setting `TUTOMAX_DEMO_MODE` (`settings.demo_mode`, default off, `dev.cmd` sets it): the intended switch for the `?today=` demo parameter in section 6 (to be wired by Qurat ul Ain).
- v0.5 (Day 5, Qurat ul Ain): section 6 bounds on dates and ids, demo `today`, attendance endpoints.
- Day 5 (Javeria, S1-16 done on my side): reset sets `password_changed_at`; OTP verify cookie uses `session_token_for`; per-IP limits on otp verify (20/10 min), otp resend (10/h) and forgot-password (10/h), 429 `rate_limited`; sections 2.6, 3.1, 4, 5. 409 `email_exists` message is now generic.
- v0.2 (Day 2): section 2 implemented. Added: integer ids and `Base`; 404 for other academy vs 403 for another tutor in the
  same academy; `/me` is the unwrapped user object plus `idle_timeout_minutes`; cookie/JWT/idle details (2.5); login rate
  limit (5 fails / 15 min) and 422 on login; `email_not_verified` carries `email`; dependencies and `ApiError` usage (2.4);
  DB field names (7b). No breaking change to v0.1 shapes.
- v0.1 (Day 1): first draft, Abdul Rehman Javaid.
- v0.3 (Day 3, Qurat ul Ain): section 6 edge cases (cancelled, inactive class, idle timeout); detail adds `class_active`.
- v0.2 (Day 2): section 6 rewritten by Qurat ul Ain to match the implemented tutor API.
- Day 2 (Javeria): sections 3 and 4 made concrete (invite expiry, 409, resend cancels, OTP limits). Implemented in S1-05/06.
- Day 3 (Javeria): section 5 implemented (S1-07); unknown-email OTP verify now answers like a first miss (attempts_left 4).
- Day 4 (Javeria, S1-16): OTP verify uniform answers, resend always 202, `is_active` checked on verify, atomic invite accept (no 500 on a race).
- v0.4 (Day 4, Abdul Rehman Javaid): section 2.6 session revocation after password change (`users.password_changed_at`, claim `pwd`, 401 `session_revoked`). Dev DB: the file must be reset once (`python -m app.db.devdb reset`).
- v0.18 (Day 8, Abdul Rehman Javaid): login lockout takes its attempt before the password is checked (one atomic statement; 30 simultaneous wrong guesses now check exactly 5, section 2.1 unchanged on the wire). New sections 24 (academy settings, audit trail, academy time zone) and 25 (Platform Admin users and health, production switch). Migration 0009 (`audit_log`, `academies.timezone`). `academy` objects of section 9 are unchanged.
