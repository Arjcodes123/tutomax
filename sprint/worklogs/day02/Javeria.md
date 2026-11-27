## Javeria, Day 2 (Wed 4 Nov 2026)
**Done:**
- S1-05: `app/backend/app/invites/` (`router.py`, `service.py`, `schemas.py`, `security.py`, `deps.py`, `errors.py`). `POST /api/invitations` (academy admin only, role tutor/parent/student, 7 day link, email through EmailService, re-inviting cancels the old link), `GET /api/invitations/{token}`, `POST /api/invitations/{token}/accept` (password rule 8+ chars with a letter and a digit, argon2 hash, user created with `email_verified=false`, invite burned, OTP emailed). Tokens stored as sha256 only.
- S1-06 (all of it): `app/backend/app/otp/` (`service.py`, `router.py`). 6 digit code, 10 min expiry, stored as HMAC (plain sha256 of 6 digits is brute-forceable), 5 wrong tries lock the code (429), resend cooldown 60 s and max 5 codes per hour, a new code cancels the old one, unknown or verified emails get a silent 202 on resend. `POST /api/otp/verify` marks the email verified and sets the same `tutomax_session` cookie as login.
- `app/main.py`: only added my two routers (shared file).
- `docs/api-contract.md`: sections 3 and 4 made concrete (my sections), changelog line added.
- `app/invites/sample_responses.json` rewritten to match the contract (Maneeha's complaint).
- Tests: `tests/test_invites.py` and `tests/test_otp.py`, 27 tests together (incl. a full invite, accept, OTP, cookie, `/auth/me` flow).
**Tests/verification:** `python -m pytest -q` from `app/backend`: my 27 pass, and the whole suite gave 84 passed (then Qurat ul Ain's tutor API landed; last full run 94 passed, 1 failed: `tests/test_teacher_api.py::test_other_academy_and_missing_are_404`, hers, not touched by me; whole suite, including Abdul Rehman Javaid's auth tests and the email tests). The flow test goes through the real cookie auth, and a tutor calling `POST /api/invitations` gets 403 with Abdul Rehman Javaid's real `require_roles`. I did not start uvicorn or hit it with a browser today.
**Problems hit:**
- Another giant heredoc died on quoting again (nothing written), so I used the file editor.
- Abdul Rehman Javaid's `deps.py`, `core/errors.py` and auth router appeared while I was working. I first wrote my own `ApiError` and error handlers, then threw that away and switched to his, plus his `hash_password`, `create_session_token`, `set_session_cookie` and login `REDIRECTS`, so there is one error format and one session cookie. For a few minutes the suite would not import because his `user.py` was half edited (`validates` not imported); it fixed itself.
- SQLite returns naive datetimes even for `DateTime(timezone=True)`, so I normalise with `as_utc()` before comparing expiries.
**Blocked on:** None
**Asks (for teammates):**
- Abdul Rehman Javaid: please confirm you are fine with the `ApiError` I now import from `app.core.errors` (I added `headers={"Retry-After": ...}` for 429) and that the OTP verify response reuses your `user_payload`. `GET /api/auth/me` for a user who has not verified yet: they get no cookie anyway, so no change needed.
- Maneeha: S1-05 and S1-06 are live and match contract sections 3 and 4 (`otp_invalid` is 422 with `attempts_left`, expiry is 410 `otp_expired`, lockout and resend limits are 429 `rate_limited` with `retry_after_seconds`). Read the OTP from `app/backend/outbox/*.json` (`meta.otp`). Invite link is `http://localhost:5173/invite/accept?token=...` (override with `TUTOMAX_FRONTEND_URL`).
- Qurat ul Ain: the seed script needs an academy admin user to send invites, and seeded users should have `email_verified=true`.
**Plan for tomorrow:** S1-07 forgot and reset password (24h token, one use, no enumeration, link `/reset-password?token=`), then help Maneeha test S1-11 against the real endpoints. Start uvicorn and curl the whole invite flow once for real.
**Hours:** worked 4 of 4 planned
