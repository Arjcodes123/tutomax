# Tutomax Sprint 1: Test Results

Run date: Sun 15 Nov 2026 (final run after the Sprint 1 code freeze; no code changed after Day 9).
Environment: Windows 11, Python 3.13, Node 24, SQLite temporary databases, Vitest with jsdom. Raw output (folder `5_Test_Results_raw`): `backend-pytest-output.txt`, `backend-junit.xml`, `frontend-vitest-output.txt`, `frontend-junit.xml`.

## 1. Summary

| Suite | Tool | Executed | Passed | Failed | Skipped | Time |
|---|---|---|---|---|---|---|
| Backend (API, models, flows) | pytest | 209 | 209 | 0 | 0 | 39 s |
| Frontend (pages, a11y, components) | Vitest + Testing Library + axe | 65 | 65 | 0 | 0 | 9 s |
| **Total** | | **274** | **274** | **0** | 0 | |

Also: TypeScript type check (`npx tsc -b`) clean; production build (`npm run build`) succeeds.

## 2. Backend results by test file

| File | Tests | Failed | Time (s) |
|---|---|---|---|
| tests/test_attendance | 23 | 0 | 6.71 |
| tests/test_auth_api | 27 | 0 | 7.30 |
| tests/test_auth_models | 5 | 0 | 0.07 |
| tests/test_auth_revocation | 5 | 0 | 0.91 |
| tests/test_auth_tokens_models | 5 | 0 | 0.08 |
| tests/test_devdb | 4 | 0 | 0.41 |
| tests/test_e2e_flows | 3 | 0 | 3.40 |
| tests/test_email_brevo | 18 | 0 | 1.82 |
| tests/test_email_failure | 5 | 0 | 0.68 |
| tests/test_email_service | 9 | 0 | 1.62 |
| tests/test_health | 1 | 0 | 0.02 |
| tests/test_invites | 16 | 0 | 1.33 |
| tests/test_invites_hardening | 3 | 0 | 0.49 |
| tests/test_otp | 18 | 0 | 2.02 |
| tests/test_password_reset | 21 | 0 | 4.74 |
| tests/test_seed | 7 | 0 | 1.46 |
| tests/test_session_revocation_flow | 10 | 0 | 2.10 |
| tests/test_teacher_api | 21 | 0 | 4.17 |
| tests/test_teacher_models | 8 | 0 | 0.13 |

## 3. Frontend results by test file

| File | Tests | Failed | Time (s) |
|---|---|---|---|
| src/test/attendance.test.tsx | 10 | 0 | 1.33 |
| src/test/auth-pages.test.tsx | 51 | 0 | 7.24 |
| src/test/ui-components.test.tsx | 4 | 0 | 0.57 |

## 4. Known test issue (reported honestly)

One frontend test, `auth-pages.test.tsx > Session expiry and access denied > redirects to screen 07 when a later API call returns session_expired`, is timing-sensitive. During the final results run it failed in 3 of 9 full-suite runs, each time while other work was still running on the machine. Alone, and in 4 consecutive full runs once nothing else was running, it passed (65 of 65), and the test file passed 5 of 5 times on its own. The cause was not isolated; it is logged for Sprint 2 (likely a race between the test's wait and the app's redirect under CPU load). The results above are from a run with nothing else running. The backend suite showed no failures in any run.

## 5. Manual and browser verification (not part of the counts above)

| What | Who | Result |
|---|---|---|
| Full demo checklist rehearsal in real Chrome (login, invite, OTP, forgot/reset, tutor dashboard, attendance), parts 1 to 6 | Abdul Rehman Javaid (Day 9) | Passed as written; one checklist error fixed |
| Same checklist, second independent rehearsal, IP limits on | Javeria (Day 9) | Passed; 429 texts, OTP resend and platform-admin invite checked |
| Keyboard (Tab) walk and contrast measurement of auth pages | Maneeha (Days 5, 9) | Passed; logical order, visible focus, text contrast at least 4.5:1 |
| Attendance UI in Chrome, including Correct marks and idle expiry | Qurat ul Ain, Maneeha | Passed |
| Swagger 'Try it out' on the invitation endpoint | Abdul Rehman Javaid (Day 10) | 201 with the documented body; 422 if the pre-filled example is used |

Not verified: a real phone (390 px and 360 px only checked in iframes), a screen reader, live Brevo email (console outbox only), and a git clone from a remote.

## 6. Defects found and fixed during the sprint (examples)

- OTP verify revealed whether an account existed (different attempts-left and status codes): fixed with uniform responses (S1-16).
- Three inputs returned HTTP 500 on the tutor API (`week_start=9999-12-31`, `today=9999-12-30`, a huge session id): now 422.
- `?today=` could bypass the future-session check on the attendance endpoint: now honoured only in demo mode.
- Mid-session expiry sent users to the login page instead of the session-expired screen: fixed.
- Login rate-limit counter grew without bound for unknown emails: bounded.
- Stale development database after a schema change crashed the seed: reset script and start-up check added (S1-19).
