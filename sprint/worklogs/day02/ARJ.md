## Abdul Rehman Javaid, Day 2 (Wed 4 Nov 2026)
**Done:**
- S1-02 closed: `@validates("email")` lowercases and trims emails on `User` and `Invitation` (`app/models/user.py`, `app/models/tokens.py`). New `tests/test_auth_tokens_models.py` (invitation, OTP, reset token, SessionSetting defaults and uniqueness, foreign keys enforced).
- S1-03 implemented:
  - `app/core/security.py`: argon2id hash/verify (never raises), dummy hash check so unknown emails take the same time, `password_problem` (8+ chars, letter and digit), JWT create/decode.
  - `app/core/errors.py`: shared `ApiError` plus handlers, so every error uses `{error:{code,message,...}}`. This covers 422, 404 and 405. Javeria already switched to it.
  - `app/deps.py`: `get_db`, `get_current_user` (sliding idle timeout, absolute 12 h cap, disabled account check), `require_roles(...)`, cookie helpers, `idle_timeout_minutes` (academy row, then platform row, then 30).
  - `app/auth/router.py`: `POST /api/auth/login`, `POST /api/auth/logout` (204), `GET /api/auth/me`, login rate limit (5 failures in 15 min per email gives 429), `email_not_verified` and `account_disabled` handling.
  - `app/main.py`: installed the error handlers and the auth router (small additions in the shared file).
- `tests/test_auth_api.py` (26 tests) and an autouse fixture in `tests/conftest.py` that resets the rate limiter.
- `docs/api-contract.md` bumped to v0.2 with changelog: DB field names (7b), cookie and JWT details (2.5), 403 vs 404 rule, `/me` shape, rate limit, `ApiError` usage.
- Standup `sprint/standups/day02/ARJ.md` with replies to Javeria, Maneeha and Qurat ul Ain.
**Tests/verification:** `python -m pytest -q` from `app/backend`: 84 passed (includes Javeria's and Qurat ul Ain's tests present on disk at that time). Covered: success sets an HttpOnly, SameSite=Lax cookie, identical response for wrong password and unknown email, unverified and disabled accounts, validation format, rate limit, `/me`, logout, tampered token, idle expiry at 31 min, sliding refresh at 29 min, absolute cap, per-academy timeout override, RBAC 401/403/200. I did not run uvicorn with a real login against `tutomax.db` today because there is no seeded user yet (needs Qurat ul Ain's seed); tests use `TestClient`.
**Problems hit:** Two shell heredocs failed on quoting again (third time as a team), so I switched to the file editor. Javeria and I briefly had two `ApiError` classes and two validation handlers. She had already moved to mine by the time I wired `main.py`, so no clash. In tests the FastAPI `TestClient` does not drop an expired cookie, so I forge tokens with old `last` timestamps instead of sleeping.
**Blocked on:** None
**Asks (for teammates):**
- Maneeha: S1-03 endpoints are in the repo. Run the backend, and you can test real login as soon as a user exists (Qurat ul Ain's seed). Tell me if any message text differs from the wireframes.
- Qurat ul Ain: please make the seed create a verified tutor and an academy admin with a known dev password (use `app.core.security.hash_password`), plus a platform-default `SessionSetting`. Also please confirm the password rule (open question 1).
- Javeria: use `app.core.security.hash_password` and `password_problem` instead of your own copies where you can, so we have one rule. On OTP success, set the cookie with `set_session_cookie(response, create_session_token(user.id))` from `app.deps` and `app.core.security`.
**Plan for tomorrow:** Review the invite and OTP endpoints against the contract, help integrate cookie issuing after OTP, run a real uvicorn login with seeded data, add `last_sent_at` if Javeria asks. Then start S1-15 prep (README run guide).
**Hours:** worked 4 of 4 planned
