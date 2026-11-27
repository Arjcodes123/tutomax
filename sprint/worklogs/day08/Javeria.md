## Javeria, Day 8 (Thu 12 Nov 2026)
**Done:**
- `app/backend/app/email/service.py`: new `EmailService.send_safe(message) -> bool`. It catches only `EmailError`, logs `email NOT sent kind=<kind> error=<text>` (no address, no body, no meta, so no OTP or link in the log) and returns False. Any other exception (a real bug) still propagates.
- Call sites switched to `send_safe`: `app/backend/app/invites/service.py` (invite mail), `app/backend/app/otp/service.py` (`send_otp`, used by accept and by resend), `app/backend/app/password_reset/service.py` (reset mail). The DB row is committed before the send, so during an outage: invite answers 201 (admin invites again = "resend"), accept answers 201 and the user goes to the OTP page (Resend), resend answers the same 202, forgot password answers the same 202 for known and unknown emails (still no account enumeration).
- `app/backend/tests/test_email_failure.py`, 5 tests: invite during outage then a new invite works end to end; accept during outage (code row exists, no mail) then Resend after the cooldown and verify works; resend during outage is a 202 with the usual body; forgot-password during outage gives identical 202 for known and unknown email, token row exists, log line present, address not in the log; `send_safe` returns the flag and does not swallow a `RuntimeError`.
- Real browser run (below).

**Tests/verification:** `python -m pytest -q` in `app/backend`: **209 passed** (204 + 5), 0 failed. Frontend not touched, not rerun.
Browser: Chrome, my own new tab on `http://localhost:5273`, backend uvicorn 8013 (private SQLite file and private outbox in my scratchpad, fresh `devdb reset`, `TUTOMAX_DEMO_MODE=1`, `TUTOMAX_FRONTEND_URL=http://localhost:5273`, `TUTOMAX_DISABLE_IP_LIMITS=1`), Vite 5273 with `API_TARGET` to 8013. I did not touch the tabs of others. Both processes were stopped by me at the end (command lines checked first), my tab closed.

**Sign-off S1-09 (frontend shell), second person: SIGNED OFF.** Logged in on the real login page as each seeded role and landed correctly: Sana Rahim (tutor) on `/teacher/dashboard` "My Schedule", Nadia Farooq (academy admin) on `/admin/dashboard`, Farah Malik (parent) on `/home`, Zain Malik (student) on `/home`, Platform Admin on `/platform`. Header shows name and role; Sign out goes to `/login` and `/api/auth/me` then answers 401. A student opening `/teacher/dashboard` or `/admin/dashboard` gets `/403` "Access denied"; a logged-out visit to `/teacher/dashboard` goes to `/login`. Not covered: idle expiry (Qurat ul Ain did it), phone widths. The role logins were driven by a small script in the page (it fills the form and clicks Sign In), not by hand typing.

**Sign-off S1-11 (invite, OTP, forgot, reset pages), second person: SIGNED OFF for what I clicked** (Abdul Rehman Javaid's own re-check of the 429 text is separate; I could not make a 429 in the browser, see "not clicked"):
- Invite accept: the link from the outbox opens "You're invited" with name, academy and role; a mismatching confirm shows "Passwords do not match."; a matching password activates and goes to `/verify-otp` with "Account activated. We emailed you a 6-digit code." and a "Resend code in 59s" countdown.
- OTP: a wrong code shows "That code is not correct or has expired. 4 attempts left. You can request a new code below."; the code from the outbox file logs in and lands on the teacher dashboard (new tutor Hina Test, empty schedule, correct).
- Used invite link opened again: "This invitation isn't valid / This link has expired or was already used." with Back to Login.
- Forgot: "Reset link emailed" with the 24 hours text; the outbox link opens "Set a new password"; the update shows "Password updated" and Go to Login. Afterwards the old password gets 401 and the new one 200 (fetch from the page).
- Used reset link again: "This reset link isn't valid ... Request a new link" (the button goes to forgot-password).
- NOT clicked: the OTP lock after 5 wrong codes and the 429 texts (Maneeha's fix), the Resend button after the countdown, forgot-password rate limit, a time-expired token. These stay jsdom and API tests. IP limits were off in my run.

**Problems hit / findings:**
1. (info) Invite to dashboard in one browser pass: first full proof of sprint criterion 1 in a real browser.
2. (low, text) The invalid-invite text says the admin "can resend a fresh invitation from Enrollment & Users", but there is no such admin screen until Sprint 2 (it is the wireframe text). Fine if we say it in the demo; nobody should click for it.
3. (info, shared cookie) My fresh tab on `localhost:5273` was already logged in as a tutor when I opened it. The cookie is per host, not per port, and all backends use the same dev secret key, so a session from another teammate's backend on `localhost` was accepted by mine. Known warning, not an app bug (production has its own key). I signed out first. Worth one line in the demo checklist: one `localhost` backend at a time, or 127.0.0.1 for the second one. Side effect: my sign-out may have cleared the cookie of someone else's localhost tab (it showed their tab on 5271 going to forgot-password later, probably Abdul Rehman Javaid's own run).
4. My first script "logged out" the student on the 403 page, which has no Sign out button; my script mistake, redone from `/home`.
5. `send_safe` logs the exception text. Brevo and the outbox backend only put a status code, an exception type name or a file error in it, but any future backend must keep that rule.
**Blocked on:** None.
**Asks (for teammates):**
- Abdul Rehman Javaid: S1-09 now has my browser run besides Qurat ul Ain's; S1-11 pages are clicked, your 429 re-check is the remaining item. Please glance at `send_safe` (error handling style) and add the shared-cookie line to the demo checklist.
- Qurat ul Ain: evidence for S1-09 and S1-11 above.
- Maneeha: nothing today.
**Plan for tomorrow:** Day 9 integration day: another pass of the demo script on my own ports with IP limits ON, the lock/429 paths via the API, a fresh-clone README attempt if Abdul Rehman Javaid has not done it, review of any late fixes before the freeze.
**Hours:** worked 4 of 4 planned
