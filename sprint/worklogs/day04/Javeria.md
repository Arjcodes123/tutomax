## Javeria, Day 4 (Fri 6 Nov 2026)
**Done:** (S1-16 part 1, capacity 50%)
- `app/backend/app/otp/service.py`:
  - `verify_otp` is uniform now: unknown, already verified, deactivated (`is_active` false, Abdul Rehman Javaid item 5), known user with no live code, and known user with an expired code all return the same 422 `otp_invalid` with `attempts_left` counting 4..0 (Abdul Rehman Javaid item 2). The 410 `otp_expired` path is gone.
  - After 5 misses on an address with nothing to verify against, a small in-memory counter (`_fake_attempt`, bounded, 10 min window, thread lock) returns the same 429 `rate_limited` as a really locked code, so 429 does not mean "account exists". A restart clears it (same trade-off Abdul Rehman Javaid accepted for the login lockout).
  - The OTP attempt counter is an atomic `UPDATE attempts = attempts + 1` (Abdul Rehman Javaid item 6, second part).
  - `resend_otp` always returns the same 202 with `resend_available_in_seconds: 60`: inside the cooldown and over the hourly cap it swallows the 429 and sends nothing (Abdul Rehman Javaid item 3, his decision). The value is a constant on purpose, the real remaining seconds would leak.
- `app/backend/app/invites/service.py` `accept_invitation`: atomic claim `UPDATE invitations SET used_at WHERE id AND used_at IS NULL` (rowcount 1 or 410), then the user insert; `IntegrityError` on the unique email is caught, rolled back, the invite is burned and the answer is 410 `invalid_link` instead of a 500 (Abdul Rehman Javaid item 6). The weak-password check still runs before the claim, so a typo does not burn the link.
- Tests: `tests/test_otp.py` updated where behaviour changed (expired is 422, resend inside cooldown and over the cap is a silent 202) plus 6 new (deactivated verify, deactivated resend, 7-step known vs unknown sequence including the 429, no-live-code vs unknown sequence, verified vs unknown, attempts incremented in the DB). New `tests/test_invites_hardening.py` (3 tests: stale-read second accept, unique-email race, weak password does not burn the link).
- `docs/api-contract.md` sections 4 and 5 and changelog. `app/backend/app/invites/sample_responses.json`: replaced the 410 sample and removed the resend 429 sample (Maneeha uses this file as reference).
**Tests/verification:** `python -m pytest -q` in `app/backend`: 146 passed (whole suite, includes teammates' tests). Not run: real uvicorn and curl against the new behaviour (TestClient only today, half day). The race tests simulate the race with a stale read and a pre-existing user; I did not fire two truly parallel requests (SQLite serialises them anyway), so they prove the code paths, not real parallelism.
**Problems hit:**
- The in-memory counter is per process: with several uvicorn workers the 429 for unknown emails would be per worker. Fine for dev and Sprint 1, to revisit on the PostgreSQL move.
- Still open from the review: item 7 (I push back, see standup), item 8 is Maneeha's (`history.replaceState`, referrer meta), items 1, 9, 10 need no action from me. Per-IP limits not started.
- A multi-line shell heredoc broke on quoting again, wrote the files with the editor.
**Session revocation design (for Abdul Rehman Javaid, nothing implemented yet):**
1. `users.password_changed_at` (DateTime tz, nullable). Needs a DB reset on Day 5 (fits S1-19 migrations, or a documented delete of `tutomax.db`).
2. `reset_password` (mine) sets `user.password_changed_at = now` in the same commit as the new hash. Any future "change password" does the same.
3. `get_current_user` (Abdul Rehman Javaid): after loading the user, if `password_changed_at` is set and `claims["iat"] < int(password_changed_at.timestamp())` answer 401 `session_expired`. `iat` is the login time and the sliding refresh keeps it, so a refreshed old cookie is revoked too. Whole-second comparison means a login in the same second as the reset still works, that is acceptable.
4. Open for Abdul Rehman Javaid: reuse `session_expired` (no frontend work, shows the login page) or add `session_revoked`? I propose reusing `session_expired`. Test I write once he agrees: login, reset the password through another client, old cookie gets 401, new login works.
5. The same column can later serve "log out everywhere".
**Blocked on:** None (item 7 and the session design wait for decisions but block nothing)
**Asks (for teammates):**
- Abdul Rehman Javaid: please review the new OTP and invite code and tests, say yes or no to the `password_changed_at` design (points 1 to 4), and give your view on my item 7 pushback.
- Maneeha: `otp_expired` and the resend 429 no longer exist (see standup). One error message on the OTP page, Resend always visible. Abdul Rehman Javaid's item 8 (token out of the URL, referrer meta) is also yours.
- Qurat ul Ain: product decision on item 7 (409 `email_exists` for an email that belongs to another academy).
**Plan for tomorrow (Day 5, Monday):** Real uvicorn run of the new OTP behaviour, per-IP limits for OTP verify/resend/forgot (in-memory, tested), session revocation on my side once Abdul Rehman Javaid agrees, then S1-16 goes to review.
**Hours:** worked 2 of 2 planned (50% day)
