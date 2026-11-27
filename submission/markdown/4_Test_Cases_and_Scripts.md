# Tutomax - Sprint 1 Test Cases

Project: Tutomax (tutor-academy management system). Sprint 1: Tue 3 Nov to Sat 14 Nov 2026.
Sprint goal: every role can log in, activate an invited account, verify with an OTP and recover a forgotten password; a Tutor lands on a working dashboard (schedule, roster) and can enter attendance.

Sources used: `app/backend/tests/*.py`, `app/frontend/src/test/*.tsx`, `README.md`, `sprint/reports/demo-checklist.md`, `sprint/reports/integration-report-day09.md`, `sprint/planning/sprint-backlog.md`, `reference/SRS_text.txt`. The complete list of automated tests is in `test_inventory.csv` (one row per test function).

---

## 1. Overview

### 1.1 Test strategy

| Level | What it checks | Tooling | Where |
|---|---|---|---|
| Unit | Models and constraints, password hashing, token/stamp helpers, email templates and backends, seed logic, dev DB checks, UI components | pytest, Vitest + Testing Library | `test_*_models.py`, `test_email_*.py`, `test_seed.py`, `test_devdb.py`, `ui-components.test.tsx` |
| API / integration | Every endpoint through FastAPI `TestClient` against a temporary SQLite DB: status codes, error format, cookies, RBAC, academy scoping, rate limits, token expiry, session revocation | pytest | `test_auth_api.py`, `test_invites*.py`, `test_otp.py`, `test_password_reset.py`, `test_teacher_api.py`, `test_attendance.py`, `test_session_revocation_flow.py`, `test_email_failure.py` |
| End-to-end flow (backend) | Whole journey admin invites -> accept -> OTP -> dashboard -> forgot/reset, plus access checks for the new tutor | pytest | `test_e2e_flows.py` |
| UI (component/page) | Each screen rendered with a mocked API: wireframe texts, validation, redirects, focus, countdowns | Vitest + React Testing Library + user-event | `auth-pages.test.tsx`, `attendance.test.tsx` |
| Accessibility | axe-core on every auth screen, keyboard order, labelled errors, page titles, radio group / status role | Vitest + axe | `auth-pages.test.tsx` (Accessibility), `ui-components.test.tsx` |
| Manual browser rehearsal | Parts 1 to 6 of the demo checklist run in real Chrome by Abdul Rehman Javaid (Day 9, clean copy, ports 8071/5271) and others on other days | Browser, Swagger UI, outbox folder | `sprint/reports/demo-checklist.md`, `sprint/reports/integration-report-day09.md`; scripted again in section 4 below |

Out of scope / never verified (stated honestly in the integration report): Playwright browser automation (none exists), PostgreSQL, a real Brevo send, a real phone, a screen reader, a contrast tool, truly parallel submits. HTTPS (NFR-3 second half) is a deployment matter and is not tested in Sprint 1.

### 1.2 How to run each suite (commands from README.md)

Prerequisites: Python 3.13, Node 24, npm 11.

| Suite | Commands |
|---|---|
| Backend (pytest) | `cd app/backend` then `python -m pip install -r requirements.txt` then `python -m pytest -q` |
| Frontend (Vitest + RTL + axe) | `cd app/frontend` then `npm install` then `npm test` |
| Frontend type check and build | `npm run build` (type check and production build; `npx tsc -b` for the type check only) |
| App for manual tests | from the project root: `$env:TUTOMAX_DEMO_TODAY = "2026-11-12"; $env:TUTOMAX_SECRET_KEY = "demo-only-key-demo-only-key-demo-only"; .\dev.cmd -Reset -NoIpLimits` (API http://localhost:8000, app http://localhost:5173) |

### 1.3 Test counts (static count of the test files)

| Suite | Test functions / `it` blocks | Cases executed (parametrized expanded) |
|---|---|---|
| Backend `app/backend/tests/test_*.py` (19 files) | 190 | 209 |
| Frontend `app/frontend/src/test/*.test.tsx` (3 files: auth-pages 39, attendance 10, ui-components 4) | 53 | 65 |

The executed counts equal the "209 passed" and "65 passed" recorded in the Day 9 integration report and the README (expansion: backend +19 from 7 parametrized tests; frontend +12 from `it.each` over 10 axe pages and 4 role landings). This document does not claim a new run; the orchestrator runs the suites.

### 1.4 Conventions used in the tables

- Test file shorthand: `BE` = `app/backend/tests/`, `FE` = `app/frontend/src/test/`. The "Automated test" column is `file::function` (for Vitest: `file::"describe > it title"`).
- Type: unit, API, E2E (backend multi-step flow), UI (rendered pages), a11y.
- SRS requirement IDs come from `reference/SRS_text.txt`. Story IDs from `sprint/planning/sprint-backlog.md` (S1-01 to S1-19).
- "Preconditions" use the pytest fixtures: `client` = TestClient on a temp SQLite DB; `seeded` = demo data from `app.seed`; `sana` = logged-in tutor Sana Rahim; `outbox` = email outbox captured by the test.
- Where a row cites several tests they are near-identical variants of one behaviour.

---

## 2. Functional test cases (automated)

### 2.1 Authentication: login, session, logout (AUTH)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-AUTH-001 | Password storage | Password is stored as an argon2 hash | none | Hash a password with the app helper | Hash is argon2 and verifies | unit | BE test_auth_api.py::test_password_hash_is_argon2 | NFR-3 | S1-03 |
| TC-AUTH-002 | Login | Successful login sets an HttpOnly cookie | Verified active user exists | POST /api/auth/login with correct credentials | 200, session cookie set with HttpOnly flag | API | BE test_auth_api.py::test_login_success_sets_httponly_cookie | FR-1.1, NFR-3 | S1-03 |
| TC-AUTH-003 | Role landing | Login returns redirect target by role | User of each role (admin, parent, student, platform admin) | Log in as each role | `redirect_to` is /admin/dashboard, /home, /home, /platform (4 cases; tutor case in TC-AUTH-002/E2E) | API | BE test_auth_api.py::test_redirect_by_role | FR-1.6, FR-1.7 | S1-03 |
| TC-AUTH-004 | Login errors | Wrong password and unknown email look identical | One user | Login with wrong password; login with unknown email | Same status and body (no account enumeration) | API | BE test_auth_api.py::test_wrong_password_and_unknown_email_are_identical | FR-1.1 | S1-03 |
| TC-AUTH-005 | Login errors | User without a password cannot log in | User created without password hash | Login | Refused with the same error | API | BE test_auth_api.py::test_user_without_password_cannot_login | FR-1.1 | S1-03 |
| TC-AUTH-006 | Login errors | Unverified email gets 403 and no cookie | Invited user, email not verified | Login with correct password | 403 `email_not_verified`, no cookie | API | BE test_auth_api.py::test_unverified_email_gets_403_and_no_cookie | FR-1.1 | S1-03 |
| TC-AUTH-007 | Login errors | Disabled account cannot log in | Deactivated user | Login | Refused | API | BE test_auth_api.py::test_disabled_account | FR-1.1, FR-1.5 | S1-03 |
| TC-AUTH-008 | Validation | Validation errors use the contract format | none | POST login with bad email / missing password | 422 `validation_error` with per-field messages (e.g. "Enter a valid email address.") | API | BE test_auth_api.py::test_login_validation_error_format; test_unknown_route_uses_error_format | NFR-12 | S1-03, S1-04 |
| TC-AUTH-009 | Brute force | Account locks after five failed attempts | One user | 5 wrong passwords, then the right one | 5 x 401, then 429 `rate_limited` with `retry_after_seconds` and Retry-After header, even for the right password | API | BE test_auth_api.py::test_rate_limit_after_five_failures | FR-1.1 | S1-03 |
| TC-AUTH-010 | Brute force | Success clears the failure counter; tracker forgets old entries | One user | 4 failures then success then 4 failures; stale tracker entries | Success resets (no lock); old entries purged | API / unit | BE test_auth_api.py::test_success_clears_failure_count; test_failure_tracker_forgets_old_entries | FR-1.1 | S1-03 |
| TC-AUTH-011 | Current user | /me requires the cookie and returns the user | Logged-in and logged-out client | GET /api/auth/me | 401 without cookie; user object with cookie | API | BE test_auth_api.py::test_me_requires_cookie; test_me_returns_user_directly | FR-1.5 | S1-03 |
| TC-AUTH-012 | Logout | Logout clears the cookie; works without a session | Logged-in / anonymous | POST /api/auth/logout | 204 and cookie cleared; 204 when no session | API | BE test_auth_api.py::test_logout_clears_cookie; test_logout_without_session_still_204 | NFR-13 | S1-03 |
| TC-AUTH-013 | Token integrity | Tampered token is rejected | Logged-in user | Alter the cookie value, call /me | 401 | API | BE test_auth_api.py::test_tampered_token_rejected | NFR-3, NFR-4 | S1-03 |
| TC-AUTH-014 | Session timeout | Idle session expires | Logged-in user | Move time past idle limit, call /me | 401 `session_expired` | API | BE test_auth_api.py::test_idle_session_expires | NFR-13 | S1-03 |
| TC-AUTH-015 | Session timeout | Active session slides | Logged-in user | Call /me within the idle window repeatedly | Session stays valid, cookie refreshed | API | BE test_auth_api.py::test_active_session_slides | NFR-13 | S1-03 |
| TC-AUTH-016 | Session timeout | Absolute session limit | Logged-in user | Advance past the absolute limit (12 h) while active | 401 expired | API | BE test_auth_api.py::test_absolute_session_limit | NFR-13 | S1-03 |
| TC-AUTH-017 | Session timeout | Academy can override the idle timeout | Academy with a session setting | Use the academy value instead of the default (30 min) | Timeout follows the academy setting | API | BE test_auth_api.py::test_academy_timeout_override | NFR-13 | S1-03 |
| TC-AUTH-018 | Revocation | Deactivated user loses the session | Logged-in user, then deactivated | Call /me | 401 | API | BE test_auth_api.py::test_deactivated_user_loses_session | FR-1.5 | S1-03 |
| TC-AUTH-019 | RBAC | `require_roles` dependency allows only listed roles | Users with different roles | Call a role-guarded route as each role | Allowed role 200, others 403 | API | BE test_auth_api.py::test_require_roles | FR-1.5, NFR-4 | S1-03 |
| TC-AUTH-020 | Password rule | Password rule has an upper length limit | none | Submit an over-long password | Rejected by validation | unit | BE test_auth_api.py::test_password_rule_has_an_upper_limit | NFR-3 | S1-03 |
| TC-AUTH-021 | Revocation | Password change revokes old session, not a new login | User with a live session | Change `password_changed_at`, call /me with old cookie, then log in again | Old cookie 401 `session_revoked`; new login works | API | BE test_auth_revocation.py::test_password_change_revokes_old_session_but_not_a_new_login | FR-1.1, NFR-13 | S1-16 |
| TC-AUTH-022 | Revocation | Users who never changed password keep working; sliding refresh keeps stamp | User without password change | Use session and let it refresh | Stays valid; stamp unchanged | API | BE test_auth_revocation.py::test_never_changed_password_keeps_working; test_sliding_refresh_keeps_the_stamp | NFR-13 | S1-16 |
| TC-AUTH-023 | Revocation | Token without stamp is revoked after a password change; naive SQLite datetimes read as UTC | Old-style token | Check against changed password | Revoked; datetime helper treats naive values as UTC | API / unit | BE test_auth_revocation.py::test_token_without_stamp_is_revoked_once_password_was_changed; test_pwd_stamp_reads_naive_sqlite_datetimes_as_utc | NFR-13 | S1-16 |
| TC-AUTH-024 | Health | Health endpoint answers ok | App running | GET /api/health | `{"status":"ok"}` | API | BE test_health.py::test_health | NFR-12 | S1-01 |

### 2.2 Data models (MOD)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-MOD-001 | User/Academy | Academy and user round trip | Empty DB | Create academy and user, read back | Stored correctly | unit | BE test_auth_models.py::test_academy_user_roundtrip | FR-1.2, FR-2.6 | S1-02 |
| TC-MOD-002 | Roles | Academy roles need an academy; platform admin has none | Empty DB | Create tutor without academy; platform admin without/with academy | Tutor without academy rejected; platform admin without academy OK; with academy rejected | unit | BE test_auth_models.py::test_academy_role_needs_academy; test_platform_admin_has_no_academy; test_platform_admin_with_academy_rejected | FR-1.2, FR-1.7, FR-2.6 | S1-02 |
| TC-MOD-003 | Users | Email is unique | One user | Create second user with the same email | Integrity error | unit | BE test_auth_models.py::test_email_unique | FR-1.1 | S1-02 |
| TC-MOD-004 | Token models | Email lowercased; invitation round trip with unique hash | DB | Create invitation | Email lowercased; token hash unique | unit | BE test_auth_tokens_models.py::test_email_lowercased; test_invitation_roundtrip_and_unique_hash | FR-1.4 | S1-02 |
| TC-MOD-005 | Token models | OTP defaults; reset token unique and FK; session setting defaults and unique | DB | Create each record | Defaults as specified; duplicates and bad FKs rejected | unit | BE test_auth_tokens_models.py::test_otp_defaults; test_reset_token_unique_and_fk; test_session_setting_defaults_and_unique | FR-1.1, NFR-13 | S1-02 |
| TC-MOD-006 | Class model | Class round trip and schedule; code unique per academy; end before start rejected | DB | Create classes | Valid saved; duplicate code in same academy and end<start rejected | unit | BE test_teacher_models.py::test_class_roundtrip_and_schedule; test_class_code_unique_per_academy; test_class_end_before_start_rejected | FR-2.1, FR-2.4 | S1-12 |
| TC-MOD-007 | Session model | Session defaults, unique slot, end after start, status values | DB | Create sessions | Defaults set; duplicate slot and bad times/status rejected | unit | BE test_teacher_models.py::test_session_defaults_and_unique_slot; test_session_end_after_start; test_session_status_values | FR-2.3 | S1-12 |
| TC-MOD-008 | Enrollment model | Enrollment unique and active derivation; foreign keys enforced | DB | Create enrollments with dates | Active flag derived from dates; FK violations rejected | unit | BE test_teacher_models.py::test_enrollment_unique_and_active_derivation; test_foreign_keys_enforced | FR-2.4, FR-2.5, NFR-10 | S1-12 |

### 2.3 Invitations and signup (INV)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-INV-001 | Create invitation | Creating an invitation needs login | Anonymous client | POST /api/invitations | 401 | API | BE test_invites.py::test_create_requires_login | FR-1.3 | S1-05 |
| TC-INV-002 | Create invitation | Admin invites: email sent, only token hash stored | Admin logged in | POST /api/invitations {email, full_name, role: tutor} | 201; invite email in outbox; DB holds a hash, not the token | API | BE test_invites.py::test_create_invitation_sends_email_and_stores_hash | FR-1.3, FR-1.4 | S1-05 |
| TC-INV-003 | Create invitation | Admin role cannot be invited | Admin logged in | Invite with role academy_admin | Rejected (validation error) | API | BE test_invites.py::test_cannot_invite_admin_role | FR-1.3 | S1-05 |
| TC-INV-004 | Create invitation | Bad email is a 422 in contract format | Admin logged in | Invite with invalid email | 422 `validation_error` | API | BE test_invites.py::test_bad_email_is_422_in_contract_format | NFR-12 | S1-05 |
| TC-INV-005 | Create invitation | Existing user email conflicts | Admin; existing user | Invite an email that already has an account | 409 conflict | API | BE test_invites.py::test_existing_user_email_conflicts | FR-1.3 | S1-05 |
| TC-INV-006 | RBAC | Only an admin may invite (real RBAC cookie) | Tutor logged in with a real session; admin with real session | Tutor POSTs invitation; admin POSTs invitation | Tutor 403; admin 201 | API | BE test_invites.py::test_non_admin_cannot_invite_with_real_rbac; test_create_with_real_rbac_cookie | FR-1.3, FR-1.5, NFR-4 | S1-05 |
| TC-INV-007 | Invitation details | Get invitation details; unknown token is 410 | Invitation sent | GET /api/invitations/{token}; GET with a made-up token | Details (name, academy, role); unknown token 410 | API | BE test_invites.py::test_get_invitation_details; test_unknown_token_is_410 | FR-1.4 | S1-05 |
| TC-INV-008 | Accept invitation | Accept creates an unverified user and sends an OTP | Valid invitation | POST accept with matching strong passwords | User created in the invited academy and role, email not verified, OTP email in outbox | API | BE test_invites.py::test_accept_creates_unverified_user_and_sends_otp | FR-1.4, FR-1.1 | S1-05, S1-06 |
| TC-INV-009 | Accept invitation | Invitation is single use | Accepted invitation | Accept the same token again | 410 | API | BE test_invites.py::test_invite_is_single_use | FR-1.3 | S1-05 |
| TC-INV-010 | Accept invitation | Expired invitation (7 days) is 410 | Invitation aged past expiry | Accept | 410 | API | BE test_invites.py::test_expired_invite_is_410 | FR-1.3 | S1-05 |
| TC-INV-011 | Accept invitation | Password validation (too short, letters only, mismatch) | Valid invitation | Accept with "short1", "allletters", mismatching confirm | 422 with the error on `password` / `confirm_password` (3 cases) | API | BE test_invites.py::test_accept_validation | NFR-3 | S1-05 |
| TC-INV-012 | Re-invite | A new invitation replaces the old link | One invitation sent | Invite the same email again; use the first link | New invite 201; old link no longer valid | API | BE test_invites.py::test_reinvite_replaces_old_link | FR-1.3 | S1-05 |
| TC-INV-013 | Hardening | Concurrent accept gives 410, not 500 | Invitation, stale read simulated | Second accept after the first; unique-email race | 410 in both cases | API | BE test_invites_hardening.py::test_second_accept_with_a_stale_read_gets_410_not_500; test_unique_email_race_is_410_not_500 | NFR-5 | S1-16 |
| TC-INV-014 | Hardening | Weak password does not burn the link | Valid invitation | Accept with weak password, then with a good one | First 422, second succeeds | API | BE test_invites_hardening.py::test_weak_password_still_does_not_burn_the_link | FR-1.4 | S1-16 |

### 2.4 OTP email verification (OTP)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-OTP-001 | Generate | Code is six digits and stored hashed | Invited user | Generate OTP | 6 digits in the email; only a hash in the DB | API | BE test_otp.py::test_code_is_six_digits_and_stored_hashed | FR-1.1, NFR-3 | S1-06 |
| TC-OTP-002 | Verify | Correct code verifies the email and logs in | Unverified user, code in outbox | POST /api/otp/verify | 200, email_verified true, session cookie set | API | BE test_otp.py::test_verify_success_marks_email_verified | FR-1.1 | S1-06 |
| TC-OTP-003 | Verify | Wrong code counts attempts | Unverified user | Send a wrong code | 422 `otp_invalid` with `attempts_left` = max - 1 | API | BE test_otp.py::test_wrong_code_counts_attempts; test_attempt_counter_is_incremented_in_the_database | FR-1.1 | S1-06 |
| TC-OTP-004 | Verify | Lockout after max (5) wrong attempts, even with the right code | Unverified user | 5 wrong codes then the right one | 429 `rate_limited` with `retry_after_seconds` | API | BE test_otp.py::test_lockout_after_max_attempts_even_with_right_code | FR-1.1 | S1-06 |
| TC-OTP-005 | Verify | Expired code answers like an unknown email | Code expired in DB | Verify with the old code; compare with unknown email | Both 422 `otp_invalid` with identical bodies | API | BE test_otp.py::test_expired_code_answers_like_unknown_email | FR-1.1 | S1-06, S1-16 |
| TC-OTP-006 | No enumeration | Unknown / verified / no-live-code emails look the same | Unknown, known, verified users | Verify sequences for each | Identical response sequences | API | BE test_otp.py::test_unknown_email_looks_like_wrong_code; test_unknown_email_looks_like_a_real_first_miss; test_known_and_unknown_emails_give_identical_sequences; test_known_user_without_a_live_code_matches_unknown_sequence; test_verified_user_matches_unknown | FR-1.1, NFR-4 | S1-16 |
| TC-OTP-007 | Resend | Resend inside cooldown is a silent 202 | OTP just sent | POST /api/otp/resend immediately; compare with an unknown email | 202 `{"resend_available_in_seconds": 60}` for both; nothing sent | API | BE test_otp.py::test_resend_inside_cooldown_is_a_silent_202 | FR-1.1 | S1-06, S1-16 |
| TC-OTP-008 | Resend | After cooldown a new code is sent and the old one cancelled | OTP older than 60 s | Resend, verify with old then new | 202; two emails; old code rejected, new code accepted | API | BE test_otp.py::test_resend_after_cooldown_sends_new_code_and_cancels_old | FR-1.1 | S1-06 |
| TC-OTP-009 | Resend | Hourly cap is silent | Many resends | Resend beyond MAX_SENDS_PER_HOUR | 202, no extra email, constant wait value (no leak) | API | BE test_otp.py::test_resend_hourly_cap_is_silent | FR-1.1 | S1-06 |
| TC-OTP-010 | Resend | Unknown or already-verified email is silent | none | Resend for unknown / verified email | 202, nothing sent | API | BE test_otp.py::test_resend_unknown_or_verified_email_is_silent | FR-1.1 | S1-06 |
| TC-OTP-011 | Deactivated | Deactivated unverified user cannot verify or get a resend | Deactivated unverified user | Verify; resend | Verify refused; resend silent | API | BE test_otp.py::test_deactivated_unverified_user_cannot_verify; test_deactivated_resend_is_silent | FR-1.5 | S1-16 |
| TC-OTP-012 | Full flow | Invite -> accept -> verify | Admin | Run the three calls | User verified and signed in | API | BE test_otp.py::test_full_flow_invite_accept_verify | FR-1.1, FR-1.4 | S1-05, S1-06 |
| TC-OTP-013 | Rate limits | Per-IP limits: resend 10/h, verify 20 across emails; per endpoint; can be disabled | none | Exceed each limit | 429 after the limit; separate buckets; disabled flag turns them off | API | BE test_session_revocation_flow.py::test_otp_resend_ip_limit_after_10; test_otp_verify_ip_limit_after_20_across_different_emails; test_ip_limits_are_per_endpoint_and_can_be_disabled | FR-1.1, NFR-4 | S1-16 |
| TC-OTP-014 | Session stamp | OTP verify issues a cookie that survives an earlier password change | User whose password changed before verify | Verify OTP | Cookie valid (stamp matches) | API | BE test_session_revocation_flow.py::test_otp_verify_cookie_survives_an_earlier_password_change | NFR-13 | S1-16 |
| TC-OTP-015 | Page (UI) | OTP page shows attempts left, accepts only digits, verifies and lands on the role home | OTP page open with an email | Wrong code; short/non-digit input; correct code | "attempts left" text with possible-expiry hint; no API call for short code; redirect to role home | UI | FE auth-pages.test.tsx::"OTP (screen 05, step 2) > shows attempts left on a wrong code and says it may also have expired (S1-16 contract)"; "...only accepts digits and refuses a short code before calling the API"; "...verifies and lands on the role home" | FR-1.1 | S1-11 |
| TC-OTP-016 | Page (UI) | Locked code and hourly limit texts | API answers 429 | Submit codes | Locked text with no countdown; per-device limit shows wait in minutes; `formatWait` gives seconds under 120, minutes above | UI | FE auth-pages.test.tsx::"OTP (screen 05, step 2) > locked code: shows the API text and no countdown (waiting does not unlock it)"; "...per-device hourly limit on verify: API text plus the wait in minutes"; "...formatWait: seconds below 120, whole minutes above" | FR-1.1 | S1-11 |
| TC-OTP-017 | Page (UI) | Resend countdown, old-backend 429, network failure, missing email | OTP page | Wait 60 s countdown; backend answers 429; network error; open without email | Button enabled after countdown, success text never claims a send; wait shown; friendly error; email field asked and focused | UI | FE auth-pages.test.tsx::"OTP (screen 05, step 2) > resend: 60 s countdown, then enabled; the success text never claims a send (the API answers 202 either way)"; "...resend against an older backend that still answers 429 shows the wait"; "...a network failure gives a friendly message, not a raw error"; "...asks for the email when arriving without one and focuses it" | FR-1.1 | S1-11 |

### 2.5 Forgot and reset password (PWD)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-PWD-001 | Forgot | Forgot sends a link and stores only a hash | Verified user | POST forgot-password | 202; reset email with link; DB stores a hash | API | BE test_password_reset.py::test_forgot_sends_link_and_stores_only_hash | FR-1.1 | S1-07 |
| TC-PWD-002 | Forgot | No enumeration: same answer for unknown email | Known and unknown email | POST for both | Identical response, no email for unknown | API | BE test_password_reset.py::test_no_enumeration_same_answer_for_unknown_email | FR-1.1, NFR-4 | S1-07 |
| TC-PWD-003 | Forgot | Email is case and space insensitive | Known user | Submit " USER@x.test " | Link still sent | API | BE test_password_reset.py::test_email_is_case_and_space_insensitive | FR-1.1 | S1-07 |
| TC-PWD-004 | Forgot | Disabled account gets no link but the same answer | Disabled user | POST | Same 202, no email | API | BE test_password_reset.py::test_disabled_account_gets_no_link_but_same_answer | FR-1.5 | S1-07 |
| TC-PWD-005 | Forgot | Malformed body is 422 | none | POST without a valid email | 422 | API | BE test_password_reset.py::test_malformed_body_is_422 | NFR-12 | S1-07 |
| TC-PWD-006 | Reset | Check token validity | Reset link sent | GET reset-password/{token} | valid: true | API | BE test_password_reset.py::test_check_token | FR-1.1 | S1-07 |
| TC-PWD-007 | Reset | Reset changes the password and login works | Reset link sent | POST new password; login with old and new | Old refused, new accepted | API | BE test_password_reset.py::test_reset_changes_password_and_login_works | FR-1.1 | S1-07 |
| TC-PWD-008 | Reset | Token is one-time use | Used token | Use token twice | Second use rejected (410) | API | BE test_password_reset.py::test_token_is_one_time_use | FR-1.1 | S1-07 |
| TC-PWD-009 | Reset | Token expires after 24 hours (and works just before) | Token aged 24 h / just under | Use token | Expired rejected; just-before accepted | API | BE test_password_reset.py::test_expired_token_after_24_hours; test_token_still_valid_just_before_24_hours | FR-1.1 | S1-07 |
| TC-PWD-010 | Reset | New request or successful reset cancels other open links | Two links requested | Request again; reset with one | Older link invalid; other open links cancelled | API | BE test_password_reset.py::test_new_request_cancels_the_old_link; test_successful_reset_cancels_other_open_links | FR-1.1 | S1-07 |
| TC-PWD-011 | Reset | Validation errors do not burn the link; expired link wins over validation error | Valid token | Submit weak (3 cases) or mismatching passwords | 422 on the right field; token still usable; expired link answers expired | API | BE test_password_reset.py::test_validation_errors_do_not_burn_the_link; test_expired_link_wins_over_validation_error | NFR-3 | S1-07 |
| TC-PWD-012 | Reset | Reset refused for a user disabled after the request | Link sent, then user disabled | Use link | Refused | API | BE test_password_reset.py::test_reset_for_user_disabled_after_request_is_refused | FR-1.5 | S1-07 |
| TC-PWD-013 | Reset | Rate limit is silent | Many requests | Exceed the limit | Same 202 answer, no extra email | API | BE test_password_reset.py::test_rate_limit_is_silent | FR-1.1 | S1-07 |
| TC-PWD-014 | Reset | Unverified invited user can reset and still needs OTP | Invited, unverified user | Reset then login | Reset works; login still 403 `email_not_verified` | API | BE test_password_reset.py::test_unverified_invited_user_can_reset_and_still_needs_otp | FR-1.1 | S1-07 |
| TC-PWD-015 | Reset | Email body never contains the password | Reset flow | Inspect outbox | Password absent | API | BE test_password_reset.py::test_email_body_never_contains_the_password | NFR-3, NFR-5 | S1-07 |
| TC-PWD-016 | Session revocation | Reset stamps the user and kills old cookies | User with live session | Reset password; use old cookie; log in again | `password_changed_at` set; old cookie dead; new login works | API | BE test_session_revocation_flow.py::test_reset_sets_password_changed_at; test_old_cookie_is_dead_after_reset_and_new_login_works; test_plain_create_session_token_is_revoked_after_reset | FR-1.1, NFR-13 | S1-16 |
| TC-PWD-017 | Session revocation | Failed reset validation does not revoke | User with live session | Submit a weak password | 422; cookie still valid | API | BE test_session_revocation_flow.py::test_validation_error_on_reset_does_not_revoke | NFR-13 | S1-16 |
| TC-PWD-018 | Rate limits | Forgot-password IP limit after 10; body same for known/unknown | none | 11 requests | 429 after 10, same body for known and unknown email | API | BE test_session_revocation_flow.py::test_forgot_password_ip_limit_after_10; test_ip_limit_body_is_same_for_known_and_unknown_email | FR-1.1 | S1-16 |
| TC-PWD-019 | Page (UI) | Forgot page validates email and always shows "Reset link emailed" | Forgot page | Empty/invalid email, then valid | Field error; neutral success screen | UI | FE auth-pages.test.tsx::"Forgot and reset password (screens 03, 04) > validates the email, then always shows \"Reset link emailed\"" | FR-1.1 | S1-11 |
| TC-PWD-020 | Page (UI) | Reset page: weak password refused, good one shows "Password updated" | Reset page with valid token | Weak then valid password | Client-side error; success screen | UI | FE auth-pages.test.tsx::"Forgot and reset password (screens 03, 04) > reset: a weak password is refused client side, a valid one shows Password updated" | FR-1.1, NFR-3 | S1-11 |
| TC-PWD-021 | Page (UI) | Used reset link shows the invalid state with a way to request a new one | Token answered invalid | Open the link | Invalid state and link to forgot page | UI | FE auth-pages.test.tsx::"Forgot and reset password (screens 03, 04) > reset: a used link shows the invalid state with a way to request a new one" | FR-1.1 | S1-11 |
| TC-PWD-022 | Page (UI) | Forgot-password hourly limit shows minutes, not 3600 seconds | API answers 429 | Submit forgot form | Wait shown in minutes | UI | FE auth-pages.test.tsx::"OTP (screen 05, step 2) > forgot password: the hourly limit shows minutes, not 3600 seconds" | FR-1.1 | S1-11 |

### 2.6 Email service (EML)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-EML-001 | Console backend | Console backend writes a JSON file to the outbox | Temp folder | Send a message | JSON file with to, subject, body, meta | unit | BE test_email_service.py::test_console_backend_writes_json | NFR-12 | S1-08 |
| TC-EML-002 | Outbox | Latest and filtering helpers | Several messages | Query by recipient and kind | Correct message returned | unit | BE test_email_service.py::test_latest_and_filtering | NFR-12 | S1-08 |
| TC-EML-003 | Templates | Invite, OTP and reset templates carry the right kind | none | Build each template | Kinds are invite/otp/reset; links and codes in the right place | unit | BE test_email_service.py::test_templates_kinds | NFR-12 | S1-08 |
| TC-EML-004 | Validation | Invalid message rejected | none | Build a message without required fields | Error raised | unit | BE test_email_service.py::test_invalid_message | NFR-12 | S1-08 |
| TC-EML-005 | Service | Service delegates to its backend | Fake backend | Send via service | Backend called | unit | BE test_email_service.py::test_service_delegates | NFR-12 | S1-08 |
| TC-EML-006 | Config | Backend selection, outbox env override | Env vars | Build backend with different env | Console by default; outbox dir follows `TUTOMAX_OUTBOX_DIR` | unit | BE test_email_service.py::test_build_backend; test_outbox_env_override; test_settings_outbox_dir_follows_env | NFR-12 | S1-08, S1-19 |
| TC-EML-007 | Brevo stub | Brevo backend is a stub in the base service tests | none | Instantiate | Stub behaviour as documented | unit | BE test_email_service.py::test_brevo_is_stub | NFR-12 | S1-08 |
| TC-EML-008 | Brevo adapter | Adapter builds the payload and returns the message id (mocked HTTP) | Mocked httpx | Send an OTP email | Correct payload to Brevo; message id returned; HTML only when present | unit | BE test_email_brevo.py::test_send_posts_the_brevo_payload_and_returns_message_id; test_html_body_is_sent_only_when_present | NFR-12, NFR-6 | S1-08 |
| TC-EML-009 | Brevo adapter | No HTTP at construction; factory builds from env; sender from env; default still console | Env vars | Build backend | No request made; correct selection and sender | unit | BE test_email_brevo.py::test_building_the_backend_does_no_http; test_factory_builds_brevo_from_env; test_sender_comes_from_env; test_default_backend_is_still_console | NFR-12 | S1-08 |
| TC-EML-010 | Brevo adapter | HTTP errors (400, 401, 403, 429, 500, 503) become EmailError without leaking the key | Mock returns each status | Send | `EmailError`; API key absent from message (6 cases) | unit | BE test_email_brevo.py::test_http_errors_become_email_error_without_leaking_the_key | NFR-6, NFR-5 | S1-08 |
| TC-EML-011 | Brevo adapter | Network failure, missing key, unexpected success shapes, logs free of OTP/key | Mocks | Send under each condition | `EmailError` (3 shapes), failure before any request when key missing; logs contain neither OTP nor key | unit | BE test_email_brevo.py::test_network_failure_becomes_email_error; test_missing_api_key_fails_before_any_request; test_unexpected_success_shapes_are_email_errors; test_service_logs_neither_otp_nor_key | NFR-6, NFR-5 | S1-08 |
| TC-EML-012 | Outage | Invite survives a mail outage and a new invite works | Backend that always fails | Create invite during outage | Invite stored, request still succeeds; later invite delivered | API | BE test_email_failure.py::test_invite_survives_mail_outage_and_new_invite_works | NFR-6 | S1-08, S1-16 |
| TC-EML-013 | Outage | Accept survives outage, then resend delivers the code | Outage during accept | Accept, then resend after recovery | Account created; code delivered on resend | API | BE test_email_failure.py::test_accept_survives_outage_then_resend_delivers_the_code | NFR-6 | S1-06 |
| TC-EML-014 | Outage | Resend and forgot-password during outage keep the same 202 | Outage | Call resend / forgot | 202 identical to normal; works after recovery | API | BE test_email_failure.py::test_resend_during_outage_is_still_202; test_forgot_password_during_outage_same_202_and_works_after | NFR-6 | S1-07 |
| TC-EML-015 | Outage | `send_safe` returns a flag and does not swallow other errors | Fake backends | Call send_safe | False on EmailError; other exceptions propagate | unit | BE test_email_failure.py::test_send_safe_returns_flag_and_does_not_swallow_other_errors | NFR-6 | S1-08 |

### 2.7 Teacher API: schedule, roster, dashboard (TCH)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-TCH-001 | Auth | Tutor routes need login and the tutor role | Seeded data | Call tutor endpoints anonymously and as a non-tutor | 401 / 403 | API | BE test_teacher_api.py::test_requires_login; test_non_tutor_forbidden | FR-1.5, NFR-4 | S1-13 |
| TC-TCH-002 | Schedule | Schedule shows only my classes | Seeded; Sana logged in | GET /api/tutor/schedule | Only Sana's classes and sessions | API | BE test_teacher_api.py::test_schedule_shows_only_my_classes | FR-3.6 | S1-13 |
| TC-TCH-003 | Schedule | Other week and empty week | Seeded | Request other `week_start` | Correct week or empty list | API | BE test_teacher_api.py::test_schedule_other_week_and_empty_week | FR-3.6 | S1-13 |
| TC-TCH-004 | Schedule | Bad date is a validation error; out-of-range dates are 422 not 500 | Seeded | week_start=notadate; 9999-12-31; 1999-01-01 | 422 in contract format (3 range cases) | API | BE test_teacher_api.py::test_schedule_bad_date_is_validation_error; BE test_attendance.py::test_out_of_range_dates_are_422_not_500 | NFR-12 | S1-13, S1-17 |
| TC-TCH-005 | Roster | Session detail with roster | Seeded; Sana | GET /api/tutor/sessions/{id} | Session plus enrolled students | API | BE test_teacher_api.py::test_session_detail_with_roster | FR-3.6 | S1-13 |
| TC-TCH-006 | Roster | Enrollment starting later is "Upcoming" | Seeded (Fatima joins next week) | Open the session | Fatima status Upcoming | API | BE test_teacher_api.py::test_upcoming_enrollment_status | FR-2.5 | S1-13 |
| TC-TCH-007 | Roster | Session without enrollments has an empty roster | Session with no students | Open it | Empty roster, 200 | API | BE test_teacher_api.py::test_session_with_no_enrollments_has_empty_roster | FR-2.4 | S1-13 |
| TC-TCH-008 | Access control | Other tutor, same academy: 403 | Seeded | Sana opens Imran's session | 403 | API | BE test_teacher_api.py::test_other_tutor_same_academy_is_403 | FR-3.3, NFR-4 | S1-13 |
| TC-TCH-009 | Access control | Other academy or missing: 404; other-academy tutor sees only own data | Seeded (two academies) | Request other academy's session; log in as Omar | 404; Omar sees only Northside | API | BE test_teacher_api.py::test_other_academy_and_missing_are_404; test_other_academy_tutor_sees_only_own | FR-2.7, NFR-4 | S1-13 |
| TC-TCH-010 | Dashboard | Dashboard summary | Seeded; Sana | GET /api/tutor/dashboard | Tiles: sessions today/week, active classes, students; next session | API | BE test_teacher_api.py::test_dashboard_summary | FR-3.6 | S1-13 |
| TC-TCH-011 | Session timeout | Idle timeout on every tutor route | Idle session | Call schedule, dashboard, session | 401 `session_expired` (3 routes) | API | BE test_teacher_api.py::test_idle_timeout_on_every_tutor_route | NFR-13 | S1-13 |
| TC-TCH-012 | Session | Tutor route refreshes cookie; garbage cookie 401; disabled tutor refused | Seeded | Call route; send junk cookie; disable tutor | Cookie refreshed; 401; refused | API | BE test_teacher_api.py::test_tutor_route_refreshes_session_cookie; test_garbage_cookie_is_401; test_disabled_tutor_is_refused | NFR-13, FR-1.5 | S1-13 |
| TC-TCH-013 | Data rules | Cancelled sessions listed but not counted; inactive class hidden | Cancelled session; inactive class | Read schedule and dashboard | Cancelled shown, not counted; inactive class hidden | API | BE test_teacher_api.py::test_cancelled_session_listed_but_not_counted; test_inactive_class_hidden_from_schedule_and_counts | FR-2.1 | S1-13 |
| TC-TCH-014 | RBAC | Every tutor endpoint returns 403 for each other role | Users of all roles | Call each endpoint per role | 403 | API | BE test_teacher_api.py::test_every_tutor_endpoint_has_403_for_each_other_role | FR-1.5, NFR-4 | S1-13 |
| TC-TCH-015 | Demo clock | `?today=` gives a sensible demo and is ignored outside demo mode; weekend rolls to Monday | Demo mode on / off | Call dashboard with `today` | Used only when `TUTOMAX_DEMO_MODE=1`; weekend anchor rolls to Monday | API | BE test_attendance.py::test_dashboard_today_parameter_gives_sensible_demo; test_today_parameter_is_ignored_outside_demo_mode; test_demo_anchor_rolls_weekend_to_monday | NFR-4 | S1-17 |
| TC-TCH-016 | Roster scoping | Roster hides a student of another academy | Cross-academy enrollment | Open roster | Foreign student not listed | API | BE test_attendance.py::test_roster_hides_student_of_another_academy | FR-2.7 | S1-13 |

### 2.8 Attendance (ATT)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-ATT-001 | Access | Attendance needs login and tutor role | Seeded | Call attendance endpoints anonymously / as non-tutor | 401 / 403 | API | BE test_attendance.py::test_attendance_requires_login_and_tutor_role | FR-1.5, FR-3.3 | S1-17 |
| TC-ATT-002 | Sheet | GET lists active students, unmarked | Sana; past session | GET attendance | Active students listed, no marks | API | BE test_attendance.py::test_get_lists_active_students_unmarked | FR-3.1 | S1-17 |
| TC-ATT-003 | Submit | Submit marks everyone and returns counts | Sana; past session | PUT marks present/absent for all | 200 with present and absent counts | API | BE test_attendance.py::test_submit_marks_everyone_and_counts | FR-3.1 | S1-17 |
| TC-ATT-004 | History | A changed mark keeps history; history is per session | Marked session | Change a mark; check history for two sessions | Both versions stored; history not mixed between sessions | API | BE test_attendance.py::test_history_kept_per_session_when_a_mark_changes; test_history_is_per_session | FR-3.4, NFR-10 | S1-17 |
| TC-ATT-005 | Validation | Must mark every student; unknown/ended student rejected; bad payloads 422 | Sana | Submit incomplete / foreign / malformed payloads | 422 (or rejection) with a clear message | API | BE test_attendance.py::test_must_mark_every_student; test_unknown_or_ended_student_rejected; test_bad_payloads_are_422; test_huge_session_id_is_422_not_500 | FR-3.1, NFR-2 | S1-17 |
| TC-ATT-006 | Access control | Other tutor same academy: 403 on GET/PUT/history; other academy: 404 | Seeded | Sana touches Imran's session; Omar's session | 403 for all three; 404 for other academy; history endpoint same | API | BE test_attendance.py::test_other_tutor_same_academy_is_403_for_all_three; test_other_academy_is_404; test_history_endpoint_other_tutor_403_other_academy_404 | FR-3.3, FR-2.7, NFR-4 | S1-17 |
| TC-ATT-007 | Rules | Future, cancelled sessions and inactive class are 409 | Seeded | Submit for each | 409 conflict | API | BE test_attendance.py::test_future_session_cancelled_and_inactive_class_are_409 | FR-3.1 | S1-17 |
| TC-ATT-008 | Session timeout | Idle timeout applies to attendance | Idle session | Submit | 401 `session_expired` | API | BE test_attendance.py::test_idle_timeout_applies | NFR-13 | S1-17 |
| TC-ATT-009 | History | History timestamps carry a UTC marker; student id is strict | Marked session | Read history | ISO time with UTC marker; non-integer ids rejected | API | BE test_attendance.py::test_history_timestamp_has_utc_marker_and_student_id_is_strict | FR-3.4 | S1-17 |
| TC-ATT-010 | Page (UI) | Roster defaults to Present, mark all present, submit shows counts | Attendance page with mocked API | Open sheet, change marks, submit | Roster with Present default; counts shown on confirmation | UI | FE attendance.test.tsx::"Attendance entry (screens 35, 36, 37) > lists the roster defaulting to Present, supports mark all present, submits and shows the counts" | FR-3.1, NFR-2 | S1-17 |
| TC-ATT-011 | Page (UI) | Already-submitted session shows saved marks and says so | Session already submitted | Open sheet | Saved marks and the "already submitted" note | UI | FE attendance.test.tsx::"Attendance entry (screens 35, 36, 37) > shows saved marks and says so when the session was already submitted" | FR-3.4 | S1-17 |
| TC-ATT-012 | Page (UI) | Screen 37 for another tutor; neutral message for missing/other-academy | API answers 403 / 404 | Open the sheet | "You're not assigned to this class." with a way back; neutral not-found message | UI | FE attendance.test.tsx::"Attendance entry (screens 35, 36, 37) > screen 37: another tutor's session shows the wireframe text and a way back, not the generic 403 page"; "...a missing or other-academy session shows a neutral message" | FR-3.3 | S1-17 |
| TC-ATT-013 | Page (UI) | API refusal on submit, future session and cancelled session cannot be submitted | Mocked API | Submit; open future/cancelled session | Alert shown, nothing confirmed; up-front warning and disabled submit; demo-date session open with no warning | UI | FE attendance.test.tsx::"Attendance entry (screens 35, 36, 37) > an API refusal on submit (future session) is shown in an alert and nothing is confirmed"; "...a session after the (demo) date says so up front and the sheet cannot be submitted"; "...a session on the demo date itself is open for marking, with no warning"; "...a cancelled session cannot be submitted" | FR-3.1 | S1-17 |
| TC-ATT-014 | Page (UI) | Idle expiry during submit goes to screen 07; demo date passed to API | Mocked API | Submit with session_expired; submit with `?today=` | Redirect to session-expired page; `today` sent and demo banner shown | UI | FE attendance.test.tsx::"Attendance entry (screens 35, 36, 37) > an idle-expired session during submit goes to screen 07"; "...passes the demo date (?today=) to the API on submit and shows the demo banner" | NFR-13 | S1-17 |
| TC-ATT-015 | Component (UI) | SegmentedControl: radio group, keyboard use, disabled, axe | Component rendered | Tab into group, arrow keys, disabled state | Named radio group, nothing selected initially; arrow key changes choice; disabled ignores clicks; no axe violations | UI / a11y | FE ui-components.test.tsx::"SegmentedControl (shared UI for the attendance sheet, screen 35) > is a named group of radios, nothing selected until chosen"; "...works with the keyboard: Tab into the group, arrow key changes the choice"; "...does not change when disabled and has no axe violations" | NFR-1, NFR-2 | S1-17, S1-18 |
| TC-ATT-016 | Component (UI) | ConfirmationPanel announces result, shows counts, takes focus | Component rendered | Render with title, message, stats | role=status text, counts, link, focus on panel, no axe violations | UI / a11y | FE ui-components.test.tsx::"ConfirmationPanel (screen 36) > announces the result, shows the counts and takes focus" | NFR-1 | S1-17, S1-18 |

### 2.9 Seed data and dev database (SEED)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-SEED-001 | Seed | Seed creates demo data (2 academies, classes, sessions) | Empty DB | Run seed | Expected academies, users, classes, sessions exist | unit | BE test_seed.py::test_seed_creates_demo_data | FR-2.6, FR-2.7 | S1-12 |
| TC-SEED-002 | Seed | Seed is idempotent; users idempotent; weekend rolls forward | DB seeded once | Run seed again; seed on a weekend | No duplicates; sessions for the coming week | unit | BE test_seed.py::test_seed_is_idempotent; test_seed_users_are_idempotent_and_weekend_rolls_forward; BE test_attendance.py::test_seed_on_sunday_has_sessions_for_the_coming_week | FR-2.3 | S1-12 |
| TC-SEED-003 | Seed | Sessions follow the weekly pattern | Seeded | Inspect sessions | Weekly pattern per class | unit | BE test_seed.py::test_sessions_follow_weekly_pattern | FR-2.3 | S1-12 |
| TC-SEED-004 | Seed | Everything is academy-consistent | Seeded | Check academy ids across records | No cross-academy links | unit | BE test_seed.py::test_everything_is_academy_consistent | FR-2.6, FR-2.7, NFR-9 | S1-12 |
| TC-SEED-005 | Seed | Partway enrollments exist (Hira left, Fatima joins) | Seeded | Inspect enrollments | Ended and upcoming enrollments present | unit | BE test_seed.py::test_partway_enrollments | FR-2.5 | S1-12 |
| TC-SEED-006 | Seed | A user exists for every role | Seeded | Inspect users | All five roles present | unit | BE test_seed.py::test_seed_has_a_user_for_every_role | FR-1.2 | S1-12 |
| TC-DEV-001 | Dev DB | Fresh schema has no problems | New DB | Run schema check | No problems | unit | BE test_devdb.py::test_fresh_schema_has_no_problems | NFR-12 | S1-19 |
| TC-DEV-002 | Dev DB | Missing column and table are reported | Stale DB | Run schema check | Problems list names them | unit | BE test_devdb.py::test_missing_column_and_table_are_reported | NFR-12 | S1-19 |
| TC-DEV-003 | Dev DB | Reset rebuilds a stale file and seeds | Stale file DB | `reset(url)` | Schema OK again, users table populated | unit | BE test_devdb.py::test_reset_rebuilds_a_stale_file_and_seeds | NFR-12 | S1-19 |
| TC-DEV-004 | Dev DB | Reset refuses non-file databases | In-memory URL | `reset("sqlite://")` | Exits with an error, nothing deleted | unit | BE test_devdb.py::test_reset_refuses_non_file_databases | NFR-12 | S1-19 |

### 2.10 End-to-end flows (backend) (E2E)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-E2E-001 | Full flow | Admin invites, tutor accepts, verifies OTP, sees dashboard, forgets and resets password | Seeded world, outbox | Run the whole journey through the API | Every step succeeds; old session dead after reset; new password works | E2E | BE test_e2e_flows.py::test_full_backend_flow | FR-1.1, FR-1.3, FR-1.4, FR-3.6, NFR-13 | S1-15 |
| TC-E2E-002 | Full flow | Reset before OTP verification still gives a valid cookie | Invited, unverified user | Reset, then verify OTP | Cookie after verify is valid | E2E | BE test_e2e_flows.py::test_reset_before_otp_verification_still_gives_a_valid_cookie | FR-1.1 | S1-15, S1-16 |
| TC-E2E-003 | Full flow | New tutor is kept out of other tutors' and academies' data | New tutor session | Open Imran's and Northside's sessions | 403 and 404 | E2E | BE test_e2e_flows.py::test_other_tutor_and_other_academy_are_kept_out_of_the_new_tutors_session | FR-3.3, FR-2.7, NFR-4 | S1-15 |

### 2.11 Frontend pages: auth, session, role landing (UI)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-UI-001 | Login page | Both fields required; first invalid field focused | Login page | Submit empty form | Field errors; focus on first invalid | UI | FE auth-pages.test.tsx::"Login (screens 01, 02) > asks for both fields and focuses the first invalid one" | FR-1.1 | S1-10 |
| TC-UI-002 | Login page | Wrong credentials show the exact wireframe text and clear the password | API answers 401 | Submit wrong password | Alert "Incorrect email or password. Please try again."; password field cleared | UI | FE auth-pages.test.tsx::"Login (screens 01, 02) > shows the exact wireframe text for wrong credentials in an alert and clears the password" | FR-1.1 | S1-10 |
| TC-UI-003 | Login page | Tutor signs in and lands on the teacher area | API answers 200 | Submit valid credentials | Navigates to /teacher/dashboard | UI | FE auth-pages.test.tsx::"Login (screens 01, 02) > signs a tutor in and lands on the teacher area" | FR-1.6 | S1-10 |
| TC-UI-004 | Login page | Unverified email goes to OTP page | API answers 403 email_not_verified | Submit | OTP page opened | UI | FE auth-pages.test.tsx::"Login (screens 01, 02) > sends a user with an unverified email to the OTP page" | FR-1.1 | S1-10 |
| TC-UI-005 | Login page | No self-sign-up link | Login page | Look for sign-up | None present | UI | FE auth-pages.test.tsx::"Login (screens 01, 02) > has no self sign-up link (FR-1.3)" | FR-1.3 | S1-10 |
| TC-UI-006 | Session expiry | Session-expired screen (07) via /me and via a later API call | Mock API answers session_expired | Load app; make an API call | Screen 07 shown | UI | FE auth-pages.test.tsx::"Session expiry and access denied (screens 07, 08) > shows the session expired screen when /me says session_expired"; "...redirects to screen 07 when a later API call returns session_expired" | NFR-13 | S1-10 |
| TC-UI-007 | Session expiry | Return to the same page after mid-session 401 and sign-in | Mid-session 401 | Sign in again | Back on the page the user was on | UI | FE auth-pages.test.tsx::"Session expiry and access denied (screens 07, 08) > returns to the page the user was on after a mid-session 401 and signing in again (Abdul Rehman Javaid finding 2)" | NFR-13 | S1-10 |
| TC-UI-008 | Revocation | `session_revoked` explained on /login (mid-session and on first load) | API answers session_revoked | Load / call API | Redirect to /login with explanation | UI | FE auth-pages.test.tsx::"Session expiry and access denied (screens 07, 08) > session_revoked sends the user to /login with an explanation (Abdul Rehman Javaid finding 4)"; "...session_revoked found on first load shows the same explanation" | FR-1.1, NFR-13 | S1-10, S1-16 |
| TC-UI-009 | Access denied | 403 opens Access denied (08); `skipForbidden` keeps the page; student blocked from teacher area | Mock API / student session | Trigger 403; open /teacher | Screen 08; page stays when skipForbidden; role guard redirects | UI | FE auth-pages.test.tsx::"Session expiry and access denied (screens 07, 08) > a 403 forbidden from the API opens the Access denied screen"; "...skipForbidden: a 403 stays on the page, a 401 still goes to the session handler"; "...a student cannot open the teacher area (role guard)" | FR-1.5, NFR-4 | S1-09, S1-10 |
| TC-UI-010 | Accept invitation | Greets invitee, validates passwords, moves to OTP | Valid invitation token | Fill passwords (weak, mismatch, good) | Name/academy/role shown; errors; OTP step | UI | FE auth-pages.test.tsx::"Accept invitation (screens 05, 06) > greets the invitee, validates the passwords and moves on to the OTP step" | FR-1.4 | S1-11 |
| TC-UI-011 | Accept invitation | Expired/used or missing token shows screen 06 and focus moves to it | Token answers 410 / none | Open link | "This invitation isn't valid" screen focused | UI | FE auth-pages.test.tsx::"Accept invitation (screens 05, 06) > shows screen 06 for an expired or used link and moves focus to it"; "...treats a missing token as invalid" | FR-1.3 | S1-11 |
| TC-UI-012 | Role landing | Admin, parent, student, platform admin land on their placeholder with shell, menu, logout | Signed in per role | Open the role home | Heading and menu item per role (4 cases) | UI | FE auth-pages.test.tsx::"Role landing pages (Sprint 2 placeholders) > %s lands on %s with the shell, a menu and a logout" | FR-1.6, FR-1.7 | S1-09, S1-10 |
| TC-UI-013 | Logout | Failed logout keeps user signed in and says so; 401 on logout still signs out | Mock logout fails / 401 | Click Sign out | Error message and stay; or sign-out | UI | FE auth-pages.test.tsx::"Role landing pages (Sprint 2 placeholders) > a failed logout keeps the user signed in and says so (Abdul Rehman Javaid finding 3)"; "...logout answering 401 (session already over) still signs the user out" | NFR-13 | S1-09 |
| TC-UI-014 | Redirects | Parent cannot open admin placeholder; "/" sends users to their own home | Signed in as parent / admin | Open /admin/dashboard; open / | Blocked; each role redirected home | UI | FE auth-pages.test.tsx::"Role landing pages (Sprint 2 placeholders) > a parent cannot open the admin placeholder, and \"/\" sends everyone to their own home"; "...\"/\" redirects an admin to /admin/dashboard" | FR-1.5, FR-1.6 | S1-09 |

### 2.12 Accessibility (A11Y)

| ID | Feature | Test case title | Preconditions | Steps / Input | Expected result | Type | Automated test | SRS | Story |
|---|---|---|---|---|---|---|---|---|---|
| TC-A11Y-001 | axe | Every auth screen has no axe violations | Each page rendered with mocked API | Render login, session expired, forgot, otp, otp without email, reset, reset invalid, invite, invite invalid, access denied; run axe | Zero violations (10 cases) | a11y | FE auth-pages.test.tsx::"Accessibility > %s page has no axe violations" | NFR-1 | S1-18 |
| TC-A11Y-002 | Errors | Field error is linked to its input and page stays axe-clean | Login page | Submit empty | Error associated via aria; zero violations | a11y | FE auth-pages.test.tsx::"Accessibility > field error is linked to its input and the page stays axe-clean" | NFR-1 | S1-18 |
| TC-A11Y-003 | Keyboard | Login form reachable by keyboard in a sensible order | Login page | Press Tab repeatedly | Email, password, submit, links in order | a11y | FE auth-pages.test.tsx::"Accessibility > the login form is reachable by keyboard in a sensible order" | NFR-1 | S1-18 |
| TC-A11Y-004 | Titles | Page title set per screen | Each page | Render | Distinct `document.title` per screen | a11y | FE auth-pages.test.tsx::"Accessibility > sets a page title per screen" | NFR-1 | S1-18 |

---

## 3. Manual test script (browser)

These steps follow `sprint/reports/demo-checklist.md` (parts 0 to 6; part 7 is a command-line check, covered by the suites in section 1.2). Part results in real Chrome are recorded in `sprint/reports/integration-report-day09.md`. Tester: any team member or marker.

### 3.0 Setup (TC-MAN-000)

1. Close old terminals. Open PowerShell in the project folder (`Tutomax`).
2. Run:
   ```
   $env:TUTOMAX_DEMO_TODAY = "2026-11-12"
   $env:TUTOMAX_SECRET_KEY = "demo-only-key-demo-only-key-demo-only"
   .\dev.cmd -Reset -NoIpLimits
   ```
   (First time on a machine: `python -m pip install -r app/backend/requirements.txt` and `cd app/frontend; npm install`.) This resets and seeds the dev DB around Thu 12 Nov, starts the API on 8000 and Vite on 5173.
3. Open http://localhost:8000/api/health: expect `{"status":"ok"}`. Open http://localhost:5173: expect the login page.
4. Open http://localhost:8000/docs in a second tab and the folder `app/backend/outbox` in Explorer (newest file on top).
5. Use one browser profile; sign out before switching users (the cookie is shared by all localhost ports).
6. Accounts (all use the same dev password, see `app/backend/app/seed.py`): admin@brightminds.test, sana.rahim@brightminds.test, imran.qureshi@brightminds.test, omar.sheikh@northside.test; new tutor created live: new.tutor@brightminds.test.
7. After any run that marked attendance or invited somebody, repeat step 2 before the next run.

| ID | Title | Preconditions | Steps | Expected result | SRS | Story |
|---|---|---|---|---|---|---|
| TC-MAN-001 | Login page and wrong password (screens 01, 02) | Setup done; signed out | 1. Open http://localhost:5173. 2. Enter sana.rahim@brightminds.test with a wrong password and submit. 3. Repeat with an unknown email and any password. (Do not repeat 5 times: the email locks for 15 minutes; restart the API if it happens.) | Login page shown. Both attempts show "Incorrect email or password. Please try again." (same text for unknown email). No sign-up link is on the page. | FR-1.1, FR-1.3 | S1-10 |
| TC-MAN-002 | Role-based landing and logout | Setup done | 1. Log in as sana.rahim@brightminds.test with the dev password. 2. Note the page. 3. Sign out (top right). 4. Log in as admin@brightminds.test. 5. Sign out. | Sana lands on /teacher/dashboard. Admin lands on the Admin placeholder (Sprint 2). Sign out returns to /login each time. | FR-1.6, NFR-13 | S1-03, S1-09, S1-10 |
| TC-MAN-003 | Admin sends an invitation (Swagger) | Setup done | 1. In http://localhost:8000/docs run POST /api/auth/login (Try it out) as admin@brightminds.test. 2. Open POST /api/invitations, Try it out, select the whole body box and replace it with `{"email": "new.tutor@brightminds.test", "full_name": "New Tutor", "role": "tutor"}`. 3. Execute. | Login returns 200. Invitation returns 201. (Executing the pre-filled "string" body gives 422 "Enter a valid email address.") A new JSON file appears in the outbox with the invite link. Send the invitation only once before copying the link (a second one cancels the first link). | FR-1.3, FR-1.4 | S1-05 |
| TC-MAN-004 | Accept invitation and set a password (screen 05) | TC-MAN-003 done; signed out in the app tab | 1. Open the newest outbox file and copy the `http://localhost:5173/invite/accept?token=...` link from the body. 2. Paste it in the app tab. 3. Check the invited name, academy and role. 4. Enter a weak password (for example 3 characters), submit. 5. Enter a good password and a different confirmation, submit. 6. Enter a good password and the same confirmation, submit. | Name, academy (Bright Minds) and role (tutor) are shown. Weak password shows the rule ("Must be at least 8 characters."). Mismatch shows "Passwords do not match.". The valid form moves to the OTP page. | FR-1.4, NFR-3 | S1-05, S1-11 |
| TC-MAN-005 | Login is refused before OTP | TC-MAN-004 done; on OTP page | 1. In another tab try to log in as new.tutor@brightminds.test with the new password. | Refused with "Please verify your email to continue." (403 email_not_verified); no session. | FR-1.1 | S1-03, S1-06 |
| TC-MAN-006 | OTP verification (screen 05 step 2) | TC-MAN-004 done | 1. On the OTP page enter a wrong 6-digit code. 2. Open the newest outbox file and read `meta.otp`. 3. Enter the real code. | Wrong code shows the attempts left (for example 4 attempts left). The real code signs the user in and opens the Teacher dashboard, empty ("Hello, New Tutor"; a new tutor has no classes). | FR-1.1, FR-3.6 | S1-06, S1-11 |
| TC-MAN-007 | Used invitation link | TC-MAN-006 done; sign out first | 1. Open the same invite link again. | Screen 06: the invitation is no longer valid (expired or already used). | FR-1.3 | S1-05, S1-11 |
| TC-MAN-008 | OTP lock and resend (optional) | A fresh invited user on the OTP page | 1. Enter 5 wrong codes. 2. Wait for the 60 second cooldown and press Resend code. 3. Enter the new code from the newest outbox file. | After 5 wrong codes the code is locked (no countdown). Resend works after the 60 s cooldown; the new code verifies. | FR-1.1 | S1-06 |
| TC-MAN-009 | Forgot password (screen 03) | TC-MAN-006 done; signed out | 1. On the login page click "Forgot password?". 2. Enter new.tutor@brightminds.test and submit. 3. Repeat with an unknown email. | Neutral message "If an account exists for <email>, a link is on its way. It works for 24 hours." Same message for the unknown email. A reset email is in the outbox only for the real user. | FR-1.1 | S1-07, S1-11 |
| TC-MAN-010 | Reset password (screen 04) | TC-MAN-009 done | 1. Copy the reset link from the newest outbox file and open it. 2. Enter a weak password, then a good password with a matching confirmation. 3. Open the same link again. 4. Log in with the old password, then with the new one. | Rule shown for the weak password. Success then back to login. Reused link shows the invalid or used screen. Old password gives the wrong-password message; the new one logs in. | FR-1.1, NFR-3 | S1-07, S1-11 |
| TC-MAN-011 | Teacher dashboard (screens 33, 34) | Setup done (seeded 12 Nov); signed out | 1. Log in as Sana. 2. Open http://localhost:5173/teacher/dashboard?today=2026-11-12. 3. Look at the week grid and the tiles. | Demo date banner shown. Week grid Mon to Fri with Math 101, Chem 2 and Physics 7. Summary tiles for sessions today and this week, active classes and students (Day 9 run: 1 / 7 / 3 / 8). | FR-3.6 | S1-13, S1-14 |
| TC-MAN-012 | Session detail and roster | TC-MAN-011 | 1. Click Math 101 on Thu 12 Nov. | Session detail with the roster (Student, Enrollment Status). Fatima Zahra is "Upcoming" (joins Math 101 next week) and is not asked for attendance; Hira has left Chem 2. | FR-3.6, FR-2.5 | S1-13, S1-14 |
| TC-MAN-013 | Mobile view (screen 41) | TC-MAN-011 | 1. Narrow the window to about 390 px or use device mode. | Stacked list view, one block per day, no horizontal scrolling. (Verified only in a desktop browser / 390 px iframe, not on a real phone.) | NFR-1 | S1-14 |
| TC-MAN-014 | Take attendance (screens 35, 36) | Logged in as Sana; demo DB freshly reset | 1. Open /teacher/sessions/4 (Math 101, Mon 9 Nov) and press Take Attendance. 2. Mark two students Absent. 3. Check the live count. 4. Submit Attendance. 5. On the confirmation press "Correct marks", change one mark and save. | All students default to Present; the count updates (for example 4 present, 2 absent). Confirmation "Attendance Saved" with Present and Absent counts and "Back to Schedule". Correction is allowed and recorded (Day 9: saved 5 / 1). | FR-3.1, FR-3.4, NFR-2 | S1-17 |
| TC-MAN-015 | Future session is refused | Logged in as Sana; demo mode on | 1. Open a Friday session of 13 Nov (for example /teacher/sessions/19) and try to take attendance. | Alert "This session has not happened yet."; the sheet cannot be submitted. | FR-3.1 | S1-17 |
| TC-MAN-016 | Access denied for another tutor's class (screen 37) | Logged in as Sana | 1. Open /teacher/sessions/24/attendance (Imran's English 5). 2. Optional: sign in as omar.sheikh@northside.test and open a Bright Minds session id. | "You're not assigned to this class." with a way back. Another academy's data answers like a missing session (404 behaviour). | FR-3.3, FR-2.7, NFR-4 | S1-13, S1-17 |
| TC-MAN-017 | Inactivity logout (optional) | Logged in | 1. Leave the app idle beyond the idle limit (default 30 minutes) and click a page. | Session expired screen (07); signing in returns to the page you were on. | NFR-13 | S1-03, S1-10 |

If something breaks: restart the API (`.\dev.cmd -Stop`, then `.\dev.cmd`) for "Too many requests" or a locked login; re-run setup step 2 for an empty dashboard or a "has not happened yet" error on a past date; `python -m app.db.devdb reset` or `.\dev.cmd -Reset` when the API says the database is out of date.

---

## 4. Requirements traceability matrix (Sprint 1 requirements)

Only requirements that Sprint 1 addresses are listed (account/access, tutor schedule/roster/attendance, multi-academy data rules, and the NFRs that apply). FR-4 to FR-8 and NFR-5 to NFR-8 and NFR-11 belong to later sprints and are out of scope. Partial coverage is stated.

| Requirement | Summary | Sprint 1 coverage | Test case IDs |
|---|---|---|---|
| FR-1.1 | Secure login and password reset | Login, lockout, OTP, forgot/reset | TC-AUTH-002 to 011, 021 to 023; TC-OTP-001 to 017; TC-PWD-001 to 022; TC-UI-001 to 004, 008; TC-E2E-001, 002; TC-MAN-001, 005 to 010 |
| FR-1.2 | Five roles | Roles in model, seed and login redirects | TC-AUTH-003; TC-MOD-001, 002; TC-SEED-006 |
| FR-1.3 | Admin-only invitations, no self-registration | Invitation API, no sign-up link | TC-INV-001 to 006, 009, 010, 012; TC-UI-005, 011; TC-MAN-001, 003, 007 |
| FR-1.4 | Invitation attaches academy and role | Accept creates user in invited academy/role | TC-INV-007, 008, 014; TC-OTP-012; TC-UI-010; TC-MAN-003, 004 |
| FR-1.5 | Role-based access | require_roles, per-role 403, role guards | TC-AUTH-007, 011, 018, 019; TC-INV-006; TC-TCH-001, 012, 014; TC-ATT-001; TC-UI-009, 014 |
| FR-1.6 | Role portals / landing | Redirect by role; tutor portal; others are placeholders | TC-AUTH-003; TC-UI-003, 012, 014; TC-MAN-002 |
| FR-1.7 | Separate Platform Admin portal | Redirect and placeholder only (portal itself is Sprint 2+) | TC-AUTH-003; TC-MOD-002; TC-UI-012 |
| FR-2.1 | Classes (create/edit/deactivate) | Only class model and active/inactive visibility; no admin UI | TC-MOD-006; TC-TCH-013 |
| FR-2.3 | Class schedule | Model and seed only | TC-MOD-007; TC-SEED-002, 003 |
| FR-2.4 | Enrollment with start and end date | Model, roster | TC-MOD-006, 008; TC-TCH-007 |
| FR-2.5 | Enrollment starting/ending partway | Upcoming and ended statuses | TC-MOD-008; TC-TCH-006; TC-SEED-005; TC-MAN-012 |
| FR-2.6 | All records stored under an academy | Models and seed consistency | TC-MOD-001, 2; TC-SEED-001, 004 |
| FR-2.7 | No cross-academy data | 404 for other academy, scoped roster | TC-TCH-009, 016; TC-ATT-006; TC-SEED-001, 004; TC-E2E-003; TC-MAN-016 |
| FR-3.1 | Tutor marks attendance per session | Attendance API and sheet | TC-ATT-002, 003, 005, 007, 010, 013; TC-MAN-014, 015 |
| FR-3.3 | Tutor cannot mark for classes not assigned | 403 same academy, 404 other academy | TC-TCH-008; TC-ATT-001, 006, 012; TC-E2E-003; TC-MAN-016 |
| FR-3.4 | Historical attendance record | History per session on every change | TC-ATT-004, 009, 011; TC-MAN-014 |
| FR-3.6 | Tutor views own schedule and roster | Schedule, roster, dashboard summary | TC-TCH-002 to 007, 010; TC-E2E-001; TC-MAN-006, 011, 012 |
| NFR-1 | Responsive, accessible UI | axe, keyboard, titles, components; mobile checked at 360/390 px in a desktop browser only | TC-A11Y-001 to 004; TC-ATT-015, 016; TC-MAN-013 |
| NFR-2 | Attendance entry simple | Defaults to Present, mark-all, counts (usability judged manually) | TC-ATT-005, 010, 015; TC-MAN-014 |
| NFR-3 | Passwords hashed; HTTPS | Hashing, password rules, HttpOnly cookie, no password in emails tested; HTTPS not tested (deployment) | TC-AUTH-001, 002, 013, 020; TC-INV-011; TC-PWD-011, 015, 020; TC-OTP-001; TC-MAN-004, 010 |
| NFR-4 | Server-side access by role and academy | RBAC, 403/404, no enumeration | TC-AUTH-013, 019; TC-INV-006; TC-OTP-006, 013; TC-PWD-002; TC-TCH-001, 008, 009, 014, 015; TC-ATT-001, 006; TC-UI-009; TC-E2E-003; TC-MAN-016 |
| NFR-9 | Multi-academy data model | Academy-consistent models and seed | TC-SEED-004 |
| NFR-10 | History not lost when enrollments change | Enrollment end dates, attendance history | TC-MOD-008; TC-ATT-004 |
| NFR-12 | Maintainability (email separated, contract formats, dev tooling) | Email service and backends, error format, dev DB, health | TC-AUTH-008, 024; TC-INV-004; TC-PWD-005; TC-EML-001 to 011; TC-DEV-001 to 004 |
| NFR-13 | Inactivity timeout, explicit logout | Idle/absolute/academy timeout, revocation, logout | TC-AUTH-012, 014 to 018, 021 to 023; TC-TCH-011, 012; TC-ATT-008, 014; TC-PWD-016, 017; TC-UI-006 to 008, 013; TC-MAN-002, 017 |
| NFR-5, NFR-6 (partial) | Protection of records; reliable notification | Only email-outage handling and key/OTP leakage checks apply in Sprint 1 (real delivery retry is Sprint 2+) | TC-EML-008 to 015; TC-INV-013; TC-PWD-015 |

### Coverage notes

- Every test function in the repository is listed in `test_inventory.csv` (190 backend + 53 frontend = 243 functions, 274 executed cases). Section 2 cites each function at least once, grouped as above.
- Honest gaps: no Playwright or other real-browser automation (manual script covers it); no PostgreSQL, real Brevo, real phone, screen reader or contrast tool testing; parallel submits and the HTTPS requirement are untested.
