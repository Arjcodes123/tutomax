## Abdul Rehman Javaid, Day 5 (Mon 9 Nov 2026)
**Done:**
- Mid-sprint check-in: `sprint/reports/mid-sprint-checkin.md` (honest burndown, risks, decisions). Found that S1-09 is missing from Maneeha's state file (phantom 5 points) and that "Done" and "points remaining" disagree for In Review stories.
- Review of Javeria's S1-16 (code as it stood at about midday; she may still be editing):
  - Landed and correct: `app/otp/router.py` now uses `session_token_for(user)`; `reset_password` sets `password_changed_at` in the same commit as the hash; new `app/otp/iplimit.py` (sliding window per IP, `request.client.host`, no X-Forwarded-For, bounded memory, thread lock, env switch) used by `/otp/verify` (20 per 10 min), `/otp/resend` (10 per hour), `/auth/forgot-password` (10 per hour). I like that the count does not depend on whether the email exists.
  - I probed it with a throwaway test (kept in my scratchpad, not in the repo): login, forgot, reset, then the OLD cookie gives 401 `session_revoked`; the old password no longer logs in, the new one does and `/me` works. The 11th forgot request gives 429 `rate_limited` with `Retry-After: 3600` and `retry_after_seconds` in the body; the 21st verify gives 429 with 600. A 429 comes before body validation, so empty bodies also count (fine).
  - Findings: (1) no tests yet for the reset revocation, the OTP cookie carrying the stamp, or the IP limits (required before S1-16 is Done); (2) `docs/api-contract.md` sections 2.6, 4, 5 still say per-IP limits are "S1-16 part 2" and the 429 for the IP limit is not listed; (3) medium for the demo: behind the Vite proxy all requests come from one address, so one person rehearsing the forgot flow 10 times locks it for everybody for an hour; (4) low: `GET /auth/reset-password/{token}` has no limit, but a 256-bit token cannot be guessed, so no action; (5) info: Retry-After is computed from the oldest hit, correct.
  - Verdict: code approved, S1-16 stays In Review until the tests and contract text are in. I told her in the standup she may edit `tests/test_auth_revocation.py` and contract 2.6/4/5 herself.
- `scripts/dev.ps1`: new switch `-NoIpLimits` (sets `TUTOMAX_DISABLE_IP_LIMITS=1` for the API it starts), usage line in the header.
- S1-13 support: re-ran the three bad inputs against Qurat ul Ain's current `teacher_api.py` (week_start 9999-12-31, today 9999-12-30, session id 99999999999999999999) plus id 0 and year 0001: all 422 now, no 500. The roster query is academy-filtered now (my finding 2). The three regression tests are not in `tests/test_teacher_api.py` yet.
**Tests/verification:**
- `python -m pytest -q` in `app/backend` at the start of the day: 146 passed (so Javeria's hookups did not break anything, but also added no tests). Not re-run after my one-line `dev.ps1` change (no Python touched).
- `dev.cmd -NoFrontend -NoIpLimits -BackendPort 8031 -Reset` with a scratch database: API healthy, 12 forgot-password requests in a row all gave 202 (limits off), `dev.cmd -Stop` stopped it. PowerShell parse check of `dev.ps1`: 0 errors.
- This was ME running my own script again, so it does NOT count as the second person's run. S1-19 stays In Review until Maneeha, Javeria or Qurat ul Ain runs it; nobody had written about it by the time I looked.
**Problems hit:**
- My first probe imported fixtures with `import *`, which skips names starting with an underscore, so the autouse limit reset did not run and the second test saw the first test's hits. A confusing "429 on the 10th request" that was my probe, not the code. Fixed the probe imports and the result was clean.
- A shell heredoc with these notes failed to parse again (same story as everybody), so the files were written with the editor.
- Not done: the S1-11 and S1-07 reviews (started reading, no findings worth writing yet), the startup warning for the default secret key, the auth edge-case tests (long password, unicode email, concurrent logins), README sync.
**Blocked on:** None
**Asks (for teammates):**
- Javeria: tests for reset revocation and IP limits, contract text (details in my standup), then S1-16 can go to Done after my second look.
- Maneeha: add S1-09 as Done to your state file; run `dev.cmd -BackendPort ... -FrontendPort ...` once and tell me what broke (that makes it S1-19's second-person run).
- Qurat ul Ain: add the three regression tests for S1-13 (inputs above) and a roster test with a student of another academy; then I mark my review as closed. Decision on item 7 still open.
**Plan for tomorrow (Day 6):** Finish the S1-11 and S1-07 reviews (real backend, real browser if Chrome is free), second look at S1-16 once the tests land, the auth edge-case tests, startup warning for the default secret key, README sync. Compile Day 5 and Day 6 burndown honestly. Nothing from Sprint 2.
**Hours:** worked 4 of 4 planned
