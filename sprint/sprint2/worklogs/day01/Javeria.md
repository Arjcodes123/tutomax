## Javeria, Day 1 (Thu 26 Nov 2026)
**Done:**
- S2-05 sign-up API: `POST /api/signup/tutor` in the new package `app/backend/app/signup/` (`router.py`, `schemas.py`, `service.py`, `linkedin.py`), registered in `main.py` (3 added lines). Order as contract 10.1: IP limit (10 per hour, `otp/iplimit.py`), all field errors together, academy code (exact message, also in `fields.academy_code`), then the email. New account is tutor, pending, unverified; `role`, `status`, `academy_id` from the applicant are ignored. Existing OTP is reused.
- No enumeration on sign-up and on the code screen: same 202 body, password hashed on both paths, registered address gets only a notice email (`email/templates.py`, at most 5 an hour per address, names no academy, repeats nothing typed). The OTP "wrong code" counter now behaves the same for new and registered addresses after resend and sign-up (`otp/service.py`).
- Open question 5: a pending, unverified sign-up is replaced; its old codes and reset links die in the same transaction; at most 5 codes an hour still holds. OTP verify now claims the code atomically, so a cancelled code cannot win a race.
- `otp/router.py` uses `redirect_for(user)`: a pending tutor goes to `/pending`.
- Contract 3.3: `linkedin_url` required when a tutor accepts an invitation (the link is not used up on a 422), ignored for other roles. Address check: `signup/linkedin.py`, never fetched.
- Valid Swagger examples on the invitation and sign-up bodies.
- Tests: new `tests/test_signup.py` and `tests/test_signup_linkedin.py`; `linkedin_url` added to the tutor-accept bodies in `test_e2e_flows.py`, `test_email_failure.py`, `test_invites.py`, `test_invites_hardening.py`, `test_otp.py`.
- S2-01, my part: README followed on a clean copy (below).
- Read Qurat ul Ain's `submission/sprint2/markdown/User_Manual_additions.md` against the code (text only, not clicked).

**Tests/verification (real runs):**
- Backend `python -m pytest -q`: **399 passed, 1 xfailed** (256 before today, plus 143 passing and the 1 expected failure in my two new files). First full run after the code had 11 failures, all old tests accepting a tutor invitation without a profile; updated.
- The 1 xfail is a real gap, left visible on purpose (see Asks, ARJ).
- Live uvicorn on 8033, scratch database and outbox: wrong code 422, bad profile 422, sign-up 202, login before OTP 403, verify gives `/pending`, `/me` with null academy, tutor and platform routes 403 `account_pending`, academy name and code in none of the applicant's sign-up, verify, `/me` and dashboard replies or the OTP mail, registered email 202 plus notice, tutor accept 422 without and 201 with a profile, 11th sign-up 429. No traceback in the API log. Server stopped.
- Frontend in the repository, end of my day: `npm test` **141 passed** (5 files), with Maneeha's accept field and sign-up pages in. The accept page works with my change.

**S2-01: README on a clean copy (second person)**
Copy of the working tree in my scratch folder (363 files; no node_modules, databases, outbox, `.git`, caches or build output), taken after my S2-05 code was written. Windows, Python 3.13.5, Node 24.16.0, npm 11.13.0. Same laptop with npm and pip caches, so not a really new machine; for Python I made a new virtual environment so that only `requirements.txt` was installed.

| README step | What I did | Result |
|---|---|---|
| 1b install | `pip install -r requirements.txt` (global, then in the new venv), `npm install` | Passed; 114 packages, 0 vulnerabilities |
| 2 tests | `python -m pytest -q` in the venv | 399 passed, 1 xfailed |
| 3 build and tests | `npm run build`, `npm test` | Build passes; 141 passed |
| 1b one command | PowerShell `.\dev.cmd -BackendPort 8034 -FrontendPort 5234` | API and Vite started; seeded the database |
| 2 by hand | `python -m app.seed` again, `devdb status`, `uvicorn` on 8035 | 0 sessions added (idempotent), schema up to date, health and `/docs` 200 |
| 4 demo accounts | All 7 logins through the Vite proxy (script) | 7 of 7, redirects as in the table |
| 5.2 invite | Chrome, `/docs`: admin login, then invitation with the pre-filled example | Invitation 201 |
| 5.3 accept | Chrome: opened the outbox link, set a password, submitted | **Step incomplete:** page requires "LinkedIn profile", README does not say so. The accept with a profile I sent by script through the proxy (201), not typed in the page |
| 5.3 and 5.4 OTP | Chrome: sign in, "Verify your email", code from the outbox | Landed on `/teacher/dashboard`, "Hello, New Tutor", all zero |
| 5.5 forgot | Chrome: `/forgot-password`, outbox link, new password | "Reset link emailed", "Password updated" |
| 1b reset and stop | `.\dev.cmd -Reset -NoFrontend`, `.\dev.cmd -Stop` | Database recreated and seeded; API stopped; ports free |

What failed or is wrong in the README:
1. Section 5.3 does not mention the LinkedIn profile for tutors.
2. Nothing on Sprint 2: no Platform Admin setup command, no onboarding, no academy code or tutor sign-up. The command exists and prints its usage.
3. Out of date: title and status say Sprint 1, admin dashboard is called a placeholder (there is a menu shell now), contract "v0.6" (now v0.7), "about 200 tests" (399), no `signup/` or `platform/` in the layout.
4. Section 5 does not say to sign out the admin: my admin session from `/docs` was also signed in on the frontend (cookie shared across ports, mentioned only in 1b). The `/docs` login body is pre-filled with placeholders, so it has to be typed.
5. Harmless: running pytest before the first `dev.cmd` leaves an empty `tutomax.db`; `dev.cmd` then says "exists but is empty" and seeds it.
Deviations and not tried: other ports than 8000 and 5173; Ctrl+C (I stopped Vite with `taskkill`; `-Stop` ends only the API, as written); `mocks/mock-api.mjs`; that old sessions are signed out after reset was not checked by hand. Two failures were my shell, not the README: `dev.cmd` called from Git Bash was "not recognized", and piping its output makes the call wait until the API stops. I did not edit the README.

**S2-03 read of the manual (Qurat ul Ain):** messages, field rules, pending texts and the replaced sign-up match the code. Small corrections: (a) "no code is sent" for an existing address is not true for an invited person who never entered the code: Resend sends them one; (b) "only the newest code works" needs "at most 5 codes an hour; after that older codes stop and no new one is sent until later"; (c) one trailing slash after the profile name is accepted.

**Problems hit:** a heredoc patch failed on quoting, so I wrote the edit scripts as files.
**Known limits (not done):**
- Login still reveals whether an address was registered (xfail test): after signing up, the chosen password gives 403 `email_not_verified` for a new address and 401 for a registered one. It needs a valid academy code, counts against the 10 per hour, and the owner gets a notice. CR-01 rule 9 as worded (the sign-up response) is met.
- Replacing unverified sign-ups: someone with a valid code can overwrite another person's unfinished sign-up; if the owner then enters the newest code, the password is the stranger's (Qurat ul Ain's note, accepted by her).
- A body that is not JSON gets 422 and does not count against the limit (checked: 12 in a row). It checks no code and creates nothing.
- An unverified sign-up blocks an invitation or academy onboarding for that address (409) and is never cleaned up.
- All counters are in memory (S2-23). Notice and OTP emails go to the console outbox only.
- S2-07 not started. No second person has reviewed my code; Maneeha ran the API from her UI test.
**Blocked on:** None
**Asks (for teammates):**
- Abdul Rehman Javaid: (1) **before S2-07:** SQLite gives the deleted last user's id to the next new user (checked on an in-memory database), and the session cookie is bound to the id, so a rejected tutor's cookie would open the newcomer's account. Please add `sqlite_autoincrement=True` (or another per-user stamp in the cookie) on `users`; contract 2.7 promises 401 after rejection. (2) The login difference above: either unverified pending accounts answer 401 at login (contract 10.1 changes) or we accept it in writing. (3) Contract: mark 2.7 OTP redirect, 3.3, 10 Built; record question 5 with "old codes and reset links die", the notice cap, and the not-JSON exception. (4) README findings 2 and 3, your setup command included. (5) The README is nobody's file in the protocol: who edits it?
- Qurat ul Ain: you are my second person for S2-05: please run sign-up, an existing email, a wrong code and a tutor invitation. Manual corrections (a) to (c). Join requests must list only pending tutors with a verified email.
- Maneeha: nothing to change; your accept field and sign-up body match the API. If you run the README, use section 5 with the profile field.
**Plan for tomorrow:** fix anything from the S2-05 review, S2-20 failure handling with Brevo mocked (real send needs the account), billing split with ARJ; S2-07 API once the user id question is fixed.
**Hours:** worked 4 of 4 planned
