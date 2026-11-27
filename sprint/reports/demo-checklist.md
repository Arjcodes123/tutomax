# Sprint 1 demo checklist (Sprint Review, Sat 14 Nov 2026)

Owner: Abdul Rehman Javaid (draft Day 7, to be rehearsed on Day 9 by two people). Length: about 10 minutes. Presenter order is a suggestion:
Maneeha (parts 2 to 4), Javeria (part 3 narration), Qurat ul Ain (parts 5 and 6), Abdul Rehman Javaid (opening, part 1, part 7 and closing).
Rehearsed end to end in real Chrome by Abdul Rehman Javaid on Day 9 (clean copy, ports 8071/5271); Javeria rehearses separately. Corrections from that run are already in the text.

## 0. Before the demo (do this 30 minutes early, in this order)
1. Close old terminals. Open PowerShell in the project folder (`Tutomax`).
2. Pick the demo date. On Sat 14 Nov the seed would roll to Mon 16 Nov and every session of that week is "in the future",
   so attendance would be refused. Seed around Thu 12 Nov instead:
   ```
   $env:TUTOMAX_DEMO_TODAY = "2026-11-12"
   $env:TUTOMAX_SECRET_KEY = "demo-only-key-demo-only-key-demo-only"
   .\dev.cmd -Reset -NoIpLimits
   ```
   This deletes the dev database, re-seeds it, starts the API on **8000** and Vite on **5173** and sets `TUTOMAX_DEMO_MODE=1`
   (needed for `?today=`). `-NoIpLimits` stops the per-IP limits from biting during the rehearsal; for the real demo start without it,
   after a restart the counters are empty anyway.
3. Check http://localhost:8000/api/health shows `{"status":"ok"}` and http://localhost:5173 shows the login page.
4. Open http://localhost:8000/docs in a second tab (used to send the invitation) and the outbox folder `app/backend/outbox` in
   Explorer, sorted by date, newest on top (used to read the invite link and the OTP, because no real email is sent).
5. Use ONE browser profile and sign out before you switch users: the cookie is shared by all `localhost` ports. One `localhost` backend at a time during the demo (all dev backends use the same dev key, so a second run on another port can log you out or in). In rehearsals with several people, a teammate's logout silently logs you out too (seen Day 9).
6. Restart the API (`.\dev.cmd -Stop`, then start again without `-Reset`) right before the demo so the in-memory lockout and
   limit counters are empty. Do not run the full test suite or two people's rehearsals against port 8000 during the demo.
7. After every rehearsal that marked attendance or invited somebody, run step 2 again (the demo expects an unmarked sheet).

Accounts (all have the same dev password, see `app/backend/app/seed.py`, or `TUTOMAX_SEED_PASSWORD`; never show it on a slide):
| Who | Email | Used in |
|---|---|---|
| Academy admin | admin@brightminds.test | part 3 (sends the invitation through the API page) |
| Tutor Sana (main account) | sana.rahim@brightminds.test | parts 1, 5, 6 |
| Tutor Imran (same academy) | imran.qureshi@brightminds.test | part 6 (the other tutor's class) |
| Tutor Omar (other academy) | omar.sheikh@northside.test | part 6 (optional) |
| New tutor, made live | new.tutor@brightminds.test | parts 3 and 4 |

| What | Where |
|---|---|
| App (use this one) | http://localhost:5173 |
| API and Swagger | http://localhost:8000/docs |
| Demo clock | add `?today=2026-11-12` to `/teacher/dashboard` once; the tab remembers it, a banner shows it |
| Emails | `app/backend/outbox/*.json` (invite link in the body, OTP in `meta.otp`) |

## 1. Login and wrong password (screens 01, 02). Presenter: Abdul Rehman Javaid or Maneeha
Say: "Tutomax is for tutoring academies. Self-registration is forbidden by the SRS (FR-1.3), so accounts exist only through invitations."
1. Open http://localhost:5173. Show the login page.
2. Enter `sana.rahim@brightminds.test` with a wrong password. Expected: the wireframe text "Incorrect email or password. Please try again."
   Say: "Same message for an unknown email, so nobody can find out who has an account."
3. Do NOT repeat this five times (it locks the email for 15 minutes; says so in the known limitations). If somebody does, restart the API.

## 2. Role based landing and logout (FR-1.6). Presenter: Maneeha
1. Log in as Sana: you land on `/teacher/dashboard`. Say: "Passwords are hashed with argon2, the session is an HttpOnly cookie, idle sessions end after 30 minutes."
2. Sign out (top right). Log in as `admin@brightminds.test`: lands on the Admin placeholder. Say: "Other dashboards are Sprint 2, the role redirect is already in."
3. Sign out.

## 3. Invitation, signup and OTP (screens 05, 06, 05 step 2). Presenter: Javeria
Say: "No self-registration: an admin invites, the invited person sets a password, then proves the email with a 6 digit code."
1. In http://localhost:8000/docs: `POST /api/auth/login` as the admin (Try it out), then `POST /api/invitations` with
   `{"email": "new.tutor@brightminds.test", "full_name": "New Tutor", "role": "tutor"}`. Expected 201.
   Swagger pre-fills the body with `"string"` values and `"role": "academy_admin"`: clicking Execute unchanged gives 422 ("Enter a valid email address."). Click in the body box, select all, and paste the JSON above first. Both buttons (Try it out, then Execute) were clicked for real on Day 10 (Abdul Rehman Javaid, own tab, 8071): login 200, invitation 201, invite link from the outbox valid.
   (The same email again gives 201 on purpose: a new invitation replaces the old one and the OLD link stops working. Checked Day 9; do not send it twice before copying the link, or copy from the newest outbox file.)
2. In the outbox folder open the newest file: copy the link `http://localhost:5173/invite/accept?token=...` from the body.
3. Paste it in the app tab (signed out). Show the invited name, academy and role. Set a weak password first (shows the rule), then a good one, confirm.
4. You arrive on the OTP page. Try to log in on another tab now: it is refused with "Please verify your email to continue." (403 email_not_verified; checked Day 8). Say: "No session until the email is proven."
5. Enter a wrong code (shows attempts left), then the real code from the newest outbox file (`meta.otp`). You land on the Teacher dashboard (empty, a new tutor has no classes).
6. Open the same invite link again: screen 06 "This link has expired or was already used." Say: "Links are single use and expire after 7 days."
7. If the OTP expires or is locked (5 wrong codes), use Resend code (60 second cooldown). If the demo state is spoiled, redo step 0.2.

## 4. Forgot and reset password (screens 03, 04). Presenter: Javeria
1. Sign out. On the login page click "Forgot password?", enter `new.tutor@brightminds.test`. Expected: neutral message "If an account exists for <email>, a link is on its way. It works for 24 hours." (same for unknown emails).
2. Open the newest outbox file, copy the reset link. Set a new password (the rule is shown). Expected: success and back to login.
3. Open the same link again: invalid or used screen. Say: "One time use, 24 hours, and all old sessions of that user are cancelled."
4. Log in with the new password. (Old password: wrong password message.)

## 5. Teacher dashboard (screens 33, 34, 41). Presenter: Qurat ul Ain
1. Sign out, log in as Sana. Open http://localhost:5173/teacher/dashboard?today=2026-11-12 (shows the demo date banner).
2. Show the week grid Mon to Fri with Sana's classes (Math 101, Chem 2, Physics 7) and the summary tiles (sessions today and this week, active classes, students).
3. Click a session (Math 101 on Thu 12 Nov): the session detail with the roster (Student, Enrollment Status). Say: "Enrollment dates matter: Hira left Chem 2 and Fatima joins Math 101 next week, so Fatima is Upcoming and is not asked for attendance."
4. Narrow the browser window to phone width (about 390 px) or use device mode: the mobile list view (screen 41), one block per day.

## 6. Attendance and access control (screens 35, 36, 37). Presenter: Qurat ul Ain
1. From a past session, for example Math 101 on Mon 9 Nov (its page is `/teacher/sessions/4`), press Take Attendance. All students default to Present; mark two Absent; the count updates; Submit Attendance.
2. Confirmation (screen 36): Present and Absent counts, Back to Schedule. Open "Correct marks" to show that a correction is allowed and recorded (history).
3. Say: "Attendance for a session that has not happened yet is refused; the demo date parameter only works because the demo server runs with TUTOMAX_DEMO_MODE=1."
   Optional: open the Thursday session from a future week via the schedule: "This session has not happened yet."
4. Access denied (screen 37): while logged in as Sana open `/teacher/sessions/24/attendance` (Imran's English 5). Expected: "You're not assigned to this class." Say: "Another academy's data answers 404, same academy but not my class answers 403."
5. Day 9 (Abdul Rehman Javaid, real Chrome): parts 1 to 6 were run end to end as written, see `integration-report-day09.md`. The phone view was checked in a 390 px iframe, not a real device.

## 7. Under the hood (one minute). Presenter: Abdul Rehman Javaid
- `cd app/backend; python -m pytest -q`: about 200 tests pass (no xfail left; the Brevo adapter tests use a mocked HTTP layer, the adapter itself is a spike). Do not run it on the demo laptop while presenting (2 minutes, writes a lot).
- `cd app/frontend; npm test` and `npm run build`: frontend tests (including axe accessibility checks) and a clean type check and build.
- Show `docs/api-contract.md` (v0.6) and the burndown report.

## Questions you may get, with the honest answers
- "Where is the admin screen for invitations?" Sprint 2; today it is an API call.
- "Is real email sent?" No, a console/outbox backend. A Brevo adapter exists as a spike, tested with mocks only, never against the real service.
- "Can two people be locked out of each other?" The login lockout is per email and in memory (known limitation).
- "Did you test on a phone?" Only at 360 px widths in a desktop browser, not on a real device or with a screen reader.

## If something breaks during the demo
| Symptom | Fix |
|---|---|
| "Too many requests" on OTP or forgot | Restart the API (`.\dev.cmd -Stop` then `.\dev.cmd`); next time use `-NoIpLimits` for rehearsals |
| Login locked for an email | Restart the API (counter is in memory) |
| Dashboard empty or "past week" | Missing `?today=2026-11-12`, or the DB was seeded on another date: step 0.2 |
| Attendance says "has not happened yet" for a past date | API started without `TUTOMAX_DEMO_MODE` (not via `dev.cmd`), or the seed date is wrong |
| API refuses to start, "database is out of date" | `python -m app.db.devdb reset` or `.\dev.cmd -Reset` |
| Port busy | `.\dev.cmd -Stop`, or `-BackendPort 8010 -FrontendPort 5180` (invite links follow the Vite port since Day 7) |
| Logged in as the wrong user | Sign out; the cookie is shared by every localhost port |
