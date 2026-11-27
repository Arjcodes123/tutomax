# Integration report, Day 9 (Fri 13 Nov 2026) - code freeze day

Author: Abdul Rehman Javaid (Scrum Master). Rehearsal person one for the demo checklist. Person two is Javeria (separate run; her line is NOT in this report).

## 1. Test counts (real runs today, repo state about 21:20)
| Suite | Result |
|---|---|
| Backend `python -m pytest -q` (app/backend) | **209 passed**, 0 failed, 51 s |
| Frontend `npm test` (Vitest + RTL + axe) | **65 passed** (3 files), 0 failed |
| Frontend `npm run build` | passes (51 modules, JS 305 kB, 93 kB gzip) |

Not run: Playwright (none exists), PostgreSQL, a real Brevo call. The suites ran on the real repo after Maneeha's invalid-invite text change and Qurat ul Ain's `tap-link` change (both saved 21:12). The browser rehearsal ran on a copy taken just before those two edits.

## 2. Demo rehearsal in a real browser (Chrome, my own new tab, `http://localhost:5271`)
Setup: clean copy of the repo without node_modules/dist/db/outbox, `npm install`, `scripts/dev.ps1 -Reset -NoIpLimits -BackendPort 8071 -FrontendPort 5271` with `TUTOMAX_DEMO_TODAY=2026-11-12`. DB created (11 tables), seed 2 academies / 5 classes / 33 sessions. Private DB and outbox in my scratchpad. Both servers stopped by me afterwards (command lines checked first), tab closed.

| Part | Result in Chrome |
|---|---|
| 0 Start-up | `-Reset` start works, health ok, Vite 200, Swagger UI at 8071/docs loads (18 operations) |
| 1 Login, wrong password | Real form: wrong password and unknown email both give "Incorrect email or password. Please try again." PASS |
| 2 Role landing, logout | Sana lands on `/teacher/dashboard`, admin on `/admin/dashboard` (Sprint 2 placeholder), Sign out goes to `/login`. PASS |
| 3 Invite, signup, OTP | Invite via the API as admin (fetch from the /docs origin, not the Swagger buttons): 201. Outbox link shows name, academy, role; 3-char password "Must be at least 8 characters."; mismatch "Passwords do not match."; good password goes to the OTP page ("Account activated...", countdown 58 s). Login before OTP: 403 `email_not_verified`. Wrong code: "4 attempts left"; real code from the outbox lands on the empty teacher dashboard ("Hello, New Tutor"). Same link again: "This invitation isn't valid". PASS, with the checklist error below |
| 4 Forgot and reset | From the login page link: neutral "If an account exists for ... It works for 24 hours."; outbox link: "Set a new password", then "Password updated"; reused link: "This reset link isn't valid"; old password refused, new one works. PASS |
| 5 Teacher dashboard | Sana with `?today=2026-11-12`: demo banner, tiles 1 / 7 / 3 / 8, next session Math 101 Thu 12 Nov, week grid; session 6 roster of 7 with Fatima Zahra "Upcoming". Phone view: dashboard in a 390 px iframe shows the stacked day list, no horizontal overflow (scroll width 375 = client width). PASS |
| 6 Attendance, access control | Session 4: sheet defaults to Present, 2 marked Absent, "4 present, 2 absent", Submit, "Attendance Saved" (4 / 2), "Correct marks" shows the "already submitted" note, one corrected, saved 5 / 1. Session 24 (Imran's): "You're not assigned to this class." Session 19 (Fri 13 Nov): "has not happened yet" alert. PASS |

### Problems found by the rehearsal
1. **Checklist error (fixed, docs only):** part 3 step 1 said a second invite to the same email gives 409. It gives 201 and the first link is cancelled (verified: the old link shows "isn't valid"). Text corrected, with a warning not to send twice before copying the link.
2. **Shared cookie, seen for real:** my session was dropped twice during parts 5/6 because teammates were signing in or out on `localhost` ports at the same time. Not an app bug (documented limitation), but a rehearsal with several people on `localhost` is unreliable. Checklist step 0.5 now says so. Workaround: log in and run a whole part in one go.
3. My own script bug (not an app bug): a double click on the reset button produced a "link isn't valid" page; a clean re-run shows "Password updated".
4. The Swagger buttons themselves were not clicked; the same endpoints were called with fetch from the /docs page. Presenters should do one dry run of "Try it out".
5. Vite listens on `localhost` only; `127.0.0.1:5271` refuses connections (teammates who use 127.0.0.1 have their own Vite settings).

## 3. Verified in real browsers vs only in tests
In a real browser (written down by someone): login, wrong password, role landing, logout (Abdul Rehman Javaid Day 9, Javeria Day 8); invite accept, weak and mismatched passwords, OTP incl. wrong code and countdown, used invite, forgot, reset, used reset (Abdul Rehman Javaid Day 8 and 9, Javeria Day 8); OTP lock after 5 wrong codes and Resend after the cooldown (Abdul Rehman Javaid Day 8); teacher schedule, session roster, attendance sheet, submit, correction, 403 page, future-session alert (Abdul Rehman Javaid Day 9, Qurat ul Ain Day 7/8, Maneeha Day 6/8); idle expiry (Qurat ul Ain Day 7); 360 px in a 360 px iframe (Maneeha Day 8), 390 px iframe (Abdul Rehman Javaid Day 9).

Only in tests (jsdom / pytest): the 429 hourly-limit texts, forgot-password rate limit, a time-expired token, cancelled or inactive-class attendance (422), concurrent invite accept, per-IP limits, email-outage paths (`send_safe`), axe accessibility checks, every RBAC combination.

Not verified at all: a real phone, a screen reader, a real narrow window (Chrome resize does not work in this setup, so iframes were used), Playwright, PostgreSQL, a real Brevo send, `dev.cmd` with real Ctrl+C or `-Reload`, port 8000 with the real DB, truly parallel submits, and the 21:12 changes (invalid-invite text, `tap-link`) in a browser by me (tests and build only).

## 4. Known limitations (honest list)
- No self-registration on purpose (FR-1.3); no admin screen for invitations until Sprint 2, the invite is an API call. A re-invite cancels the old link.
- Login lockout and OTP/limit counters are in memory per process: a restart clears them, two backends are not coordinated. Per-IP limits share one bucket behind the Vite proxy.
- The dev cookie is per host, not per port, and all dev backends share one public dev secret key (start-up warning exists): parallel `localhost` sessions log each other out or in. Production needs its own key.
- Email is console/outbox only; the Brevo adapter is a spike tested with mocks, never run against Brevo.
- SQLite only; written for PostgreSQL but never run on it. No Alembic migrations (a documented reset script instead).
- The demo clock (`?today=`) works only with `TUTOMAX_DEMO_MODE=1` (dev start sets it); the demo DB must be seeded around 12 Nov because on 14 Nov the seed week would be in the future.
- Admin, parent/student and platform dashboards are placeholders (Sprint 2).
- Accessibility: axe in tests and a few hand Tab walks only; no screen reader, no contrast tool, no real phone.
- Known low items: password-reset timing difference between known and unknown emails (30 ms vs 10 ms); `send_safe` logs error text (future mail backends must not put secrets in it); the new `.gitignore` is untested because there is no git repository here.

## 5. Sign-offs from Abdul Rehman Javaid
- **S1-15 (my half): SIGNED OFF.** README walk on a clean copy (Day 8) and checklist parts 1 to 6 end to end in Chrome (today) work as written after the corrections above. **Status stays In Review**, because the task needs two people: it becomes Done when Javeria writes her rehearsal line. If it is not there on Day 10 morning, I do not mark it Done.
- **S1-09:** two written second-person lines exist (Qurat ul Ain Day 7, Javeria Day 8); I also used the shell today (login as 3 roles, protected pages, logout) with no finding. Setting Done is Maneeha's, from those lines.
- **S1-11:** my line stands (Day 8 click-through, signed off from my side) and Javeria's second-person line exists (Day 8); today I ran the same pages once more, no regression. The 429 hourly-limit text remains tests only.
- S1-01 to S1-04 and S1-19: unchanged, Done.

## 6. Code freeze
Freeze: end of Fri 13 Nov. After it only Day 10 morning exceptions (a demo-breaking bug, agreed by the Scrum Master and written in the standup). Numbers of record: backend 209, frontend 65, build OK. Any exception must re-run both suites.
