## Javeria, Day 7 (Fri 4 Dec 2026), integration day
**Done:**
- **Fresh-database run of my areas (my own work, not a second-person run): 67 of 67 checks, no traceback.** Run twice with the same result, the second time after my change below and with the tree as it stood then (it already had the Product Owner's `app/student` route and CSV fix, both still being worked on).
- **Second-person run of Abdul Rehman Javaid's login lockout (S2-23): 29 of 31. The restart criterion passes; one defect (parallel guesses).** Below.
- **S2-23, my part, resend timing:** `POST /api/otp/resend` answered about 1.5 s later for an address with an unfinished account than for an unknown one when the mail provider was slow. The lookup and the email now happen after the 202 (`app/otp/router.py`, `app/otp/service.py` `resend_otp_later`; 2 tests in `tests/test_otp.py`; 3 lines in contract section 4, which is mine). No table, no migration, same answer.
- **State file:** S2-15 Done (second-person runs of the API, the pages and my two fixes, accepted in `reports/po-acceptance-1.md`). S2-19 stays In Review, S2-20 Blocked, S2-23 In Progress (1).

**What I ran 1: fresh database, my areas** (script `jav7/fresh.py` in the session scratchpad; own file, own outbox, console email, uvicorn 8497, per-IP limits on, no seed; today = 2026-12-04; by API, no browser)
1. `alembic upgrade head` on an empty file, one head **0007**, `alembic check` clean, downgrade to base, upgrade again. `devdb status` exit 3, `create_admin`, status exit 0 with 1 user. Academy onboarded.
2. Invitations: admin, tutor (refused without a profile address; made-up handle accepted), two students with `class_id`, parent with `child_user_id`, pending list, resend (old link 410), used link 410, registered address 409, `link_applied: true`, codes verified.
3. Join requests: two sign-ups, approve, reject, regenerate (old code refused).
4. Attendance: one absent mark; the submit sends nothing; the command sends 2 alerts (student, parent); a second run none.
5. Fee 1000 + 16.5 % tax: 2 invoices of 1165.00, no duplicates on a second generation; no reminder at 14 days, 3 reminders with `--date` 3 days before due; the admin's button.
6. Payments: own invoice only; six starts at once give one attempt; declined, then paid; paid invoice 409; webhook forged and old 400, signed applies once, repeat duplicate; parent sees the child's invoice only; the overdue run sends nothing for paid invoices.
7. Dashboard revenue 2330.00; attendance report answers. Seen, not judged: the CSV now starts with a byte order mark; `GET /api/student/dashboard` answered 200 for a student.
8. Forgot and reset password (old session signed out); resend of a code, new code verifies; unknown address same answer.
SQL writes: one, to age a code past the 60 s resend wait.

**What I ran 2: login lockout (S2-23, Abdul Rehman Javaid)** (script `jav7/lock.py`; database from `alembic upgrade head`, uvicorn 8496 and a second process on 8495 on the same file, console email)
| Case | Result |
|---|---|
| Five wrong passwords, sixth try | 401 x5, then 429 `rate_limited`, about 900 s, `Retry-After` equal |
| Right password while locked; other capitals and spaces | 429, no cookie |
| Tries while locked | Add no rows, the lock is not extended |
| **Restart the API**; second process on the same database | Still locked in both |
| Five failures split over two processes; unknown address | Lock together; the 429 is the same for known and unknown |
| Another address | Logs in |
| Rows aged by SQL to 14 and 16 minutes | 14: locked, about 60 s left. 16: right password works. Old rows are deleted |
| Four wrong, right, four wrong, right | Never locked |
| 422 field errors | Do not count |
| **30 wrong guesses at the same instant** (a real and an unknown address) | **DEFECT: 19 of 30 had the password checked (401), 11 got 429**, both times. Locked afterwards |
| Password reset while locked | Reset works; the new password still answers 429 until the window passes (observation) |
| 613 character address | 401, stored in full in a `String(254)` column (observation) |
| Migration 0005 | From head down to 0004 on a copy with rows, up again, `alembic check` clean; no traceback |

The defect: `app/auth/router.py` reads the count (`seconds_locked`) before the slow password check and writes the failure after it, so guesses sent together all see "fewer than 5". The limit of NFR-4 holds for guesses one after another, not for a burst. A right password inside a burst should get in the same way (my inference, not run). Possible fix: write the attempt row before the check and count it, then delete on success. His file, I changed nothing. The long address: I expect PostgreSQL to refuse it with an error (not run); a length check in `LoginIn` would do.

**Tests/verification (real runs):**
- 10 related files (`test_otp`, `test_signup`, `test_email_failure`, `test_session_revocation_flow`, `test_password_reset`, `test_e2e_flows`, `test_login_lockout`, `test_notifications`, `test_invitation_links`, `test_payments`): **214 passed**. I did not run the whole backend suite, and no frontend tests (I changed no frontend file).
- Resend timing, live, mail backend slowed to 1.5 s (`jav7/timing.py`, uvicorn 8493, 4 rounds): before, median known 1534 ms, unknown 27 ms; after, **15 ms and 16 ms**, 7 of 7, each new code arrived and the newest verified. Small sample on one laptop. My own work: needs a second person.
- Demo start from empty (private file, API 8494, `dev.cmd -NoFrontend`): `devdb reset --no-seed`, `create_admin`, `dev.cmd` starts without seeding, platform admin logs in, 0 academies, `-Stop` works. I did not start the frontend through `dev.cmd`.
- All my servers stopped, ports 8493 to 8497 free.

**Problems hit:** my fresh-run script first left the tutor out of the new class (422), fixed in the script. The 10-file test run took almost 4 minutes while others worked.
**Not done / limits (said plainly):**
- **S2-19 is In Review, not Done:** my 67 checks are my own run. The Product Owner said she runs it today; I had no written result from her when I finished.
- **S2-23 In Progress (1 left):** forgot-password and resend timing are done; the per-IP counters (sign-up, code check, resend, forgot) and the "no live code" miss counter are still in memory, a restart clears them. Persisting them needs a new table and a reset of every dev database, I will not do that the day before the Review. The resend change and the forgot-password change have no second-person run.
- **S2-20 Blocked:** no Brevo account or verified sender; no real email ever sent; I read no `.env`.
- Not run: any browser, a real phone, PostgreSQL, a real payment gateway. S2-26 (1) not started (Day 8).
**Blocked on:** S2-20: Brevo account and verified sender (owner). Paddle sandbox keys (owner).
**Asks (for teammates):**
- **Everyone, demo from an empty database** (checked today). In PowerShell, with your own `TUTOMAX_DATABASE_URL` (or the default file, which this deletes):
  `cd app/backend`; `python -m app.db.devdb reset --no-seed`; `python -m app.platform.create_admin --email <address> --name "<name>"`; `cd ../..`; `.\dev.cmd`.
  Order matters: `dev.cmd` seeds a database with no users, and `-Reset` always seeds. The shared `app/backend/tutomax.db` is **out of date** today (`devdb status`), so plain `dev.cmd` asks to delete it; I did not touch it. In a second terminal with the same variables, from `app/backend`: `python -m app.billing.generate`, then `python -m app.notifications.send`; if the frontend is not on 5173 set `TUTOMAX_FRONTEND_URL` there. Restart the API after rehearsals (per-IP limits: 10 sign-ups an hour from one machine).
- Abdul Rehman Javaid (README and these files are yours):
  (1) The lockout defect above. S2-23 should not be shown as "5 attempts, always".
  (2) README 5.1 "works on an empty database": it does, but `create_admin` on a new file creates the tables without an Alembic version, and a later `alembic upgrade head` then fails ("already exists", reproduced). Recommend `devdb reset --no-seed` first, or stamp the new file.
  (3) README is old: "Sprint 2 so far (after Day 2)" and 5.3 and 5.4 say invitation screen, join approval, classes, fees, payments and reports are not built (pages are at `/admin/users`, `/admin/join-requests`, `/admin/fees`, `/admin/reports`, `/home/fees`). Section 8 still lists in-memory login lockout, forgot-password timing and "no delivery status". Missing: the empty-database steps above, the generation and notification commands, the test cards (contract 16), "reset the dev database once" (head 0007).
  (4) `docs/launch-checklist.md`: head is **0007**, not 0005; schedule `python -m app.notifications.send` (hourly) beside generation; section 4 "the reminder has no history" is no longer true (the `notifications` table stores it; there is still no retry and no admin view). Your two sentences on the FakeGateway and daily generation are right.
  (5) Your Day 7 runs were on head 0005, so they do not cover 0006, 0007 or notifications; mine above does, by API.
- Qurat ul Ain: (1) S2-19 second-person run and your verdict, so I can set it Done; (2) your decision on the lockout defect for S2-23; (3) my two timing changes could be run with `jav7/timing.py` if you want S2-23 looked at again.
- Maneeha: `POST /api/otp/resend` now sends the email just after the answer; if your walk reads the outbox at once after Resend, wait a moment.
**Plan for tomorrow (Day 8):** my paragraph and test results for S2-26, set S2-19 by the Product Owner's verdict, demo my parts (invitations, join requests, fees by command, test payment). No new code.
**Hours:** worked about 4 of 4 planned
