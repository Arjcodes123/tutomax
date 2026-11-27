## Javeria, Day 5 (Mon 9 Nov 2026)
**Done:** (S1-16 finished on my side, now In Review for Abdul Rehman Javaid)
- `app/backend/app/password_reset/service.py`: `reset_password` sets `user.password_changed_at = now` in the same commit as the new hash (Abdul Rehman Javaid's design, he approved me editing it). A 422 or 410 does not touch it.
- `app/backend/app/otp/router.py`: verify uses `session_token_for(user)` instead of `create_session_token(user.id)` (cookie carries the `pwd` claim).
- New `app/backend/app/otp/iplimit.py`: in-memory sliding-window per-IP limiter as a FastAPI dependency. OTP verify 20 per 10 min, OTP resend 10 per hour, forgot-password 10 per hour, per `request.client.host` (X-Forwarded-For deliberately NOT trusted). Over the limit: 429 `rate_limited` with `Retry-After` and `retry_after_seconds`. The count ignores whether the email exists, so nothing leaks. `TUTOMAX_DISABLE_IP_LIMITS=1` turns it off (Abdul Rehman Javaid's `dev.cmd -NoIpLimits` sets it). Wired in `otp/router.py` and `password_reset/router.py`.
- `app/backend/app/invites/service.py`: 409 `email_exists` message is now the PO's generic text ("This email cannot be invited. Check the address or contact support."). Assertion added in `tests/test_invites.py`.
- Tests: new `tests/test_session_revocation_flow.py` (10 tests: reset sets the column; old cookie gets 401 `session_revoked` after a reset done from another client, new login works; weak password does not revoke; OTP cookie after an earlier reset still works; plain `create_session_token` is revoked (documents why the router change matters); forgot 11th request 429 with Retry-After; same 429 body for known and unknown email; resend 11th; verify 21st across different emails; limits are per endpoint and the env switch works). `tests/conftest.py` (shared file): small autouse fixture that resets the IP limits.
- Docs `docs/api-contract.md`: 2.6 (hookups done; I only edited the lines about the OTP router, as Abdul Rehman Javaid allowed), 3.1 (generic 409 and trade-off), 4 (IP limits, cookie, known limitation reworded), 5 (revocation done, forgot IP limit), changelog.
**Tests/verification:**
- `python -m pytest -q` in `app/backend`: 156 passed (146 + 10 new), about 42 s.
- Real uvicorn on port 8013, private fresh DB file via `TUTOMAX_DATABASE_URL` (`devdb reset`), curl: admin login, invite 201, accept 201, wrong OTP 422 (attempts_left 4), right OTP 200 with cookie and /me 200, forgot 202, weak-password reset 422 (session still 200 on /me), real reset 200, then the old cookie gets 401 `session_revoked` with the exact text, old password 401, new password login 200 and /me 200. Second user: reset BEFORE OTP verify, then OTP verify 200 and /me 200 (the case the router change fixes). IP limits with curl: forgot 202 x8 then 429 (earlier calls count, 10 in total), verify 422 up to the 20th then 429, resend 202 x10 then 429, `Retry-After` header and body present, an existing login cookie is not affected. I stopped the server afterwards (checked the listener's command line first, only mine).
- `dev.cmd -NoIpLimits` on port 8045: 12 forgot requests all 202.
**Problems hit:**
- My first curl count looked off (429 at the 9th forgot) because the earlier flow calls count too. Correct behaviour, not a bug.
- Behind the Vite proxy every browser request comes from 127.0.0.1, so everybody shares one bucket in dev. Fine for Sprint 1, written in the contract; production needs a trusted-proxy setting.
- A private DB does not isolate the email outbox: `ConsoleEmailBackend` always writes to `app/backend/outbox/`. My run wrote 6 files there; I deleted only those (they had my `j5.` test addresses). Suggestion for Abdul Rehman Javaid: a `TUTOMAX_OUTBOX_DIR` setting (config is his).
- IP counters are per process (several workers means several buckets), same as the login lockout and my OTP fake counter.
- Not covered: two truly parallel reset requests (SQLite serialises them), same as Friday.

### S1-19 (Abdul Rehman Javaid's `dev.cmd`) as the second person: what really happened
Run from PowerShell in the repo root, `TUTOMAX_DATABASE_URL` pointing at a private file, ports 8043 / 5243.
Worked:
1. `.\dev.cmd -BackendPort 8043 -FrontendPort 5243` with no DB file: "No dev database yet: creating and seeding it", 11 tables, seed, uvicorn up, health check passed, Vite ready in about 1.3 s. Roughly 20 s from start to usable site.
2. Login as `sana.rahim@brightminds.test` through the Vite proxy 200, `/api/tutor/dashboard` through the proxy 200, `/me` direct on 8043 200, SPA `/login` 200. The private file was used, not `tutomax.db`.
3. Killing the Vite process ended the script and its `finally` stopped the API too (8043 free, pid file removed). Real Ctrl+C untested (no interactive terminal).
4. Port held by another program (plain `python -m http.server` on 8044): refused with "Port 8044 is used by another program (pid ..., python.exe). Close it or pick another port, e.g. -BackendPort 8054.", exit code 1, the other program untouched. Good message.
5. `-NoFrontend` then `-Stop`: API up, "Stopped backend pid ...", port free. `-NoIpLimits` works.
Problems:
1. **Shared pid and log files.** `.dev/backend.pid` and `.dev/backend.log*` are one set per checkout. Today another teammate used them at the same time: my first attempt saw a pid file with somebody else's API (port 8031) and a few minutes later no file. `Stop-Old` runs BEFORE the port check and kills whatever pid the file names, so running `dev.cmd` with your own ports can stop a teammate's API on a different port from the same checkout, and two people overwrite each other's pid and log. Real students have separate clones so the risk is smaller, but in our shared folder it is real. Suggest `backend-<port>.pid` and `.log` per port. From reading the code (not triggered) a refused foreign port also stops the pid-file API first.
2. In PowerShell you must type `.\dev.cmd`. `cmd //c "dev.cmd"` from Git Bash said "not recognized". The README should say `.\dev.cmd`.
3. The outbox is not private (above), so a "private DB" is not fully private for the invite/OTP flows.
4. Nothing in the README or the script help says that `TUTOMAX_DATABASE_URL` works with it; one line would help the second person.
Not tested: `-Reload`, the interactive y/N stale-DB prompt, real Ctrl+C, running on port 8000 with the real `tutomax.db` (I stayed off the shared file on purpose).
My verdict for Abdul Rehman Javaid: S1-19 works for a second person on the happy path, with the pid-file clash as the one real finding. He can count my run as the "second person ran it" for that path if he agrees.
**Blocked on:** None
**Asks (for teammates):**
- Abdul Rehman Javaid: please review S1-16 (router, service, `iplimit.py`, tests, contract). Consider per-port pid files in `dev.ps1` and a `TUTOMAX_OUTBOX_DIR` setting. S1-05/06/07 are still In Review since Day 3.
- Maneeha: 429 `rate_limited` can now come from OTP verify, resend and forgot-password (see standup). `dev.cmd -NoIpLimits` for browser test runs.
- Qurat ul Ain: item 7 text is in. Please run `dev.cmd` yourself once too.
**Plan for tomorrow:** Fix whatever Abdul Rehman Javaid finds in S1-16; review S1-11 (Maneeha's invite, OTP, forgot, reset pages) against the real API; look at Qurat ul Ain's attendance API when it lands. No new features from me.
**Hours:** worked 4 of 4 planned
