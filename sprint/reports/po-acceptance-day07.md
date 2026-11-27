# Product Owner acceptance pass, Day 7 (Wed 11 Nov 2026)

Product Owner: Qurat ul Ain. Criteria: `sprint/planning/acceptance-criteria.md` (S1-01 to S1-15), `sprint/planning/scope-change-day04.md` (S1-17),
backlog line for S1-16, S1-18, S1-19. Rule I apply (PROTOCOL + mid-sprint decision): ACCEPT only when every scenario is evidenced AND the
Definition of Done is met, which includes **a second person who ran it and wrote it down**. As PO I do not accept my own stories alone.

## My own evidence today (real Chrome, own tab, own ports)
- Backend uvicorn 8012 (private SQLite DB in my scratchpad, seeded for 2026-11-11, `TUTOMAX_DEMO_MODE=1`, private outbox), Vite 5175 with proxy to 8012.
  Both stopped afterwards (I checked their command lines first); my tab closed.
- Real suites run today: backend `python -m pytest -q` **204 passed**; frontend `npm test` **63 passed** (3 files), `npm run build` passes (also after my change below).
- Seed on an empty DB: 2 academies, 16 users (1 admin, 3 tutors, 10 students, 1 parent, 1 platform admin), 5 classes, 33 sessions, 27 enrollments, `$argon2id` hashes;
  second seed run: 0 sessions added, counts unchanged, my attendance rows kept (idempotent).
- Browser: login as the seeded tutor, Attendance list page, attendance sheet, keyboard walk, submit, Correct marks, resubmit, idle expiry (details in my Day 7 worklog).

## Verdicts

| Story | Verdict | Evidence / reason |
|---|---|---|
| S1-01 Repo skeleton | **ACCEPT** | pytest runs (204 pass), app starts with defaults and no `.env` (`find` shows no `.env` file, dev defaults in `core/config.py`), Javeria ran `dev.cmd` as second person (S1-19). Open: nobody has done a literal fresh clone; carried to S1-15. |
| S1-02 DB models | **ACCEPT** | All required tables exist on a fresh DB (academies, users, invitations, otp_codes, password_reset_tokens, session_settings + class/session/enrollment/attendance), hashes are argon2id, no SQLite-only feature found in review (Abdul Rehman Javaid, Day 3 and Day 4). PostgreSQL itself never run (Sprint 2). |
| S1-03 Auth API | **ACCEPT** | Abdul Rehman Javaid real uvicorn run (Day 3), Javeria review (Day 3), 26+ tests. Today I added a real-browser login and a real idle expiry: backend with `TUTOMAX_IDLE_MINUTES=1`, after about 70 s idle the next click went to "Your session has expired" (screen 07). Wrong-password text and 403 are covered by tests and Abdul Rehman Javaid's real runs; I did not retype them in Chrome today. |
| S1-04 API contract | **ACCEPT** | Contract v0.6 lists method, path, request, response and errors; Maneeha and I built against it and shapes matched real responses (Abdul Rehman Javaid Day 6 reading, my runs). |
| S1-05 Invitation and accept | **ACCEPT** | Abdul Rehman Javaid second-person run on 8065 (invite 201, link single use 410, weak/300-char password 422, no academy/role in the accept body), reviewed in writing. "Admin can resend" = a new invite to the same email cancels the old link (contract section 3); there is no admin UI for it until the Sprint 2 admin dashboard. |
| S1-06 OTP | **ACCEPT** | Abdul Rehman Javaid real run: file in outbox, wrong code attempts_left, lock after 5, resend cooldown 60 s and hourly limit. Frontend text for the lock is Maneeha's S1-11 fix (see S1-11). |
| S1-07 Forgot / reset | **ACCEPT** | Abdul Rehman Javaid review Day 6 plus Javeria's e2e test (reset, old cookie 401, old password refused). Known low item (30 ms vs 10 ms timing) written as a Sprint 2 limit. |
| S1-08 Email service | **ACCEPT** | Outbox JSON files exist (3 in `app/backend/outbox`), backend switch by `EMAIL_BACKEND`; Brevo adapter is now a spike with mocks only and is NOT part of the acceptance (never talked to Brevo). |
| S1-09 Frontend shell | **ACCEPT** (I am the second person) | Build passes. Today I used the shell against the real backend in Chrome: login, protected `/teacher/*` pages, Sign out button, redirect to the session-expired screen after idle. Browser storage: `grep` of `src` shows only `sessionStorage` for the demo date (no token); the token is the HttpOnly cookie. Maneeha can set Done; Abdul Rehman Javaid's line is no longer needed. |
| S1-10 Login and error pages | **ACCEPT** | Abdul Rehman Javaid written approval (Day 4) with text check against screens 01, 02, 07, 08; findings 2 to 4 fixed and tested (Day 6); today I saw screen 07 for real. Access denied (08) and wrong-password text only in jsdom tests plus Abdul Rehman Javaid's code read, not clicked by me today. |
| S1-11 Invite, OTP, forgot, reset pages | **REJECT (not yet)** | Abdul Rehman Javaid did NOT sign off (required fix: 429 text). Maneeha says the fix landed today (63 tests green), but nobody has re-checked it and the pages were never clicked through in a real browser with the real backend (Abdul Rehman Javaid plans Day 9, Maneeha says jsdom only). Accept when Abdul Rehman Javaid writes the sign-off and someone clicks invite, OTP (with countdown), forgot, reset and the expired screens once. |
| S1-12 Models and seed | **ACCEPT** | Abdul Rehman Javaid glance (Day 4); my fresh-DB seed today and the second run (no duplicates); a second academy, 10 students, Fatima Upcoming and an ended enrollment exist; no passwords printed. |
| S1-13 Tutor API | **ACCEPT** | Abdul Rehman Javaid approved (Day 4/5, three 500s fixed with regression tests), Javeria reviewed Day 6 (403/404 order, academy filter), e2e test covers colleague 403 and other-academy 404 on all paths; each endpoint has a 403 test. Real run of schedule and session in Chrome today. |
| S1-14 Teacher dashboard UI | **REJECT (not yet)** | Criteria are met in my runs and Maneeha's review approved it, but the DoD second-person run is not clean: Maneeha herself wrote her Day 6 run was "partly unreliable" (shared tab flipped to my port) and that she will re-run S1-14 on Day 7. Today's worklog only reports the attendance pages at 360 px, not the schedule/roster/stacked list. Accept when she writes one line that she ran screens 33, 34 and 41 (360 px) in her own tab. |
| S1-15 End-to-end and docs | **REJECT** | In progress (Abdul Rehman Javaid, 3 points left). README sync and `sprint/reports/demo-checklist.md` are drafts; nobody has walked the demo script or followed the README from a fresh clone. Planned for Day 9. |
| S1-16 Security hardening | **ACCEPT** | Abdul Rehman Javaid "Done from my side" after a real run and reading each test; Javeria re-probed my gating and `Z` fixes on Day 7 (all ignored/refused correctly with demo mode off). Notes (shared IP bucket behind the Vite proxy, in-memory counters) are written in the contract and demo checklist. |
| S1-17 Attendance entry | **REJECT today (my story, 1 point left)** | Scenarios 1 to 4, 6 to 8 are met and evidenced: sheet defaults to Present, Fatima (Upcoming) not listed, submit gives counts, saved marks reload, correction updates (5 rows, history 7 = 5 first marks + 2 changes, no duplicates), screen 37 for another tutor, future session refused, 401 after idle. Maneeha ran the UI in Chrome (approve). Missing for DoD: **Abdul Rehman Javaid's written sign-off of the attendance backend** (asked Day 6, he re-checks today). Scenario 5 (cancelled / inactive class 422) is covered by pytest only, not in a browser. Decision for the cut line: **keep S1-17 in Sprint 1**, ask Abdul Rehman Javaid for the sign-off; accept on Day 8 if it arrives. |
| S1-18 Browser tests, a11y, mobile | **REJECT (not yet)** | `npm test` 63 passed, axe checks present, 24 px targets measured. But Abdul Rehman Javaid has not re-checked it, there is no Playwright run, contrast was never checked with a tool, Tab walk by hand only on login/attendance, no screen reader, no phone. Accept when Abdul Rehman Javaid re-checks and the known gaps are written in the worklog / retro notes. |
| S1-19 Dev DB lifecycle | **ACCEPT** | Javeria's second-person run (Day 5) and Abdul Rehman Javaid's Day 6 fixes re-tested on two ports. Not covered, said openly: real Ctrl+C, `-Reload`, port 8000 with the real DB. |

Count: ACCEPT 14 (S1-01 to S1-10, S1-12, S1-13, S1-16, S1-19), REJECT/not yet 5 (S1-11, S1-14, S1-15, S1-17, S1-18).
Points (computed): accepted 3+5+8+2+5+5+5+3+5+5+5+8+5+5 = **69 of 103**; open 34 (S1-11 8, S1-14 8, S1-15 5, S1-17 8, S1-18 5).

## Sprint-level criteria (backlog, 5 items)
1. Invite to dashboard: API chain proven by Abdul Rehman Javaid/Javeria runs and Javeria's e2e test; the browser chain (S1-11 pages) is NOT clicked yet. **Open.**
2. Exact wrong-password text and expired screens: text in code and tests, expired-session screen seen in Chrome today; invite/reset expired screens not clicked. **Partly.**
3. Tutor sees own classes only: proven (tests, real runs, screen 37 in Chrome). **Met.**
4. argon2, HttpOnly, idle expiry: all met, idle expiry now seen in a real browser. **Met.**
5. Backend tests and build pass (204 / 63 / build OK); README run guide not yet verified from scratch. **Open (S1-15).**

## Things I did NOT verify (honest list)
Phone, screen reader, truly parallel submits, PostgreSQL, a real Brevo call, a literal fresh clone, the demo script end to end.
