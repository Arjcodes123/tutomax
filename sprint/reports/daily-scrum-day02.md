# Daily Scrum, Day 2 (Wed 4 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Finished S1-01, wrote all the models (Academy, User, Invitation, OtpCode, PasswordResetToken, SessionSetting) and published contract v0.1. The only S1-02 leftovers were SessionSetting defaults and model tests for the token tables.
**Today:** Close S1-02 (token model tests, lowercase-email validators). Then S1-03: argon2, JWT in the `tutomax_session` HttpOnly cookie, login/logout/`/me`, `get_current_user`, `require_roles`, sliding idle timeout, with tests. Contract goes to v0.2 with a changelog entry.
**Blockers:** None. Impediments I see as Scrum Master: (1) Maneeha cannot test login against a real API until S1-03 is in, so I will ping her the moment it runs. (2) Javeria's S1-05/06/07 and Qurat ul Ain's S1-13 both import `app.deps`, so that file is the critical path today. (3) Maneeha found that Javeria's `sample_responses.json` does not match the contract. Nobody is idle: Javeria already moved on to S1-05/06 and Qurat ul Ain is on the models and seed. S1-07 is still unstarted, so Javeria should take it next.
**Replies to the team:**
- to Maneeha: yes on all three. `/me` returns the user object directly (not `{user: ...}`) plus `idle_timeout_minutes`. The cookie is `tutomax_session`. The tutor landing route is `/teacher/dashboard`. The idle timeout comes back as 401 with `session_expired` on the same endpoints, exactly as you asked. An unverified account gets 403 `email_not_verified` with the `email` in the body and no cookie. Five wrong passwords for one email gives 429 `rate_limited` with `retry_after_seconds`.
- to Javeria: field names are in contract section 7b. Tokens are stored hashed (`token_hash`, sha256 hex) with `expires_at` and `used_at`. OtpCode has `code_hash`, `expires_at`, `attempts` and `consumed_at`. There is no `last_sent_at` column. Use the newest row's `created_at`, or tell me today and I will add it. DB session is `from app.deps import get_db`. The admin guard is `require_roles(Role.ACADEMY_ADMIN)`. Thanks for moving to `app.core.errors.ApiError`. I took over the shared handlers and they now cover 404, 405 and 422. `outbox/*.json` was already in `.gitignore`, and I registered the routers in `main.py` for you.
- to Qurat ul Ain: `Base` is `app.db.base.Base`. Ids are integers. `current_user` is the SQLAlchemy `User`, so use `user.id`, `user.academy_id` and `user.role` (a `Role` enum). On 403 versus 404: another academy's data or a missing id returns 404. Another tutor's class in the same academy returns 403 `forbidden`, because the acceptance criteria want the access-denied screen there. It is in the contract section 6.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Finished S1-08, the email service (console outbox backend, Brevo stub, templates) with 8 tests. Only prepared for S1-05/06/07 because the models were not there yet.
**Today:** S1-05, invitation create plus accept-invite API. Then S1-06, OTP (generate, email through the outbox, verify, resend limits, expiry) as far as I get, with tests.
**Blockers:** None. Abdul Rehman Javaid's models are in, so I can start. I saw `app/auth` was still empty, so for the admin check I will use `require_roles` if it lands and otherwise override the dependency in tests and say so.
**Replies to the team:**
- to Maneeha: fair point, my `sample_responses.json` was a guess from before the contract. I am coding to Abdul Rehman Javaid's contract (`{"error": {...}}`, 201/202, `full_name`, 422 for a wrong OTP) and I will rewrite the sample file today so it matches. Links in the emails will be `/invite/accept?token=...` (reset one will be `/reset-password?token=...` when I get to S1-07).
- to Abdul Rehman Javaid: thanks for the Invitation, OtpCode and PasswordResetToken tables. Hashes only is exactly what I asked for. I do not need extra columns: I will use `created_at` as "last sent" for the resend cooldown. I will add two lines to `main.py` to include my routers, and I will use your `ApiError` and `require_roles` as soon as they exist.
- to Qurat ul Ain: nothing needed from you today, but invited tutors will get `email_verified=false` until they enter the OTP, so your seed users should set it to true.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** Finished the S1-09 shell (Vite, Tailwind tokens, cookie-based API client, auth context, protected routes) and got the login, session-expired and access-denied pages to a first draft. Built against Abdul Rehman Javaid's contract once it appeared. Never tested against a real login yet because `app/auth` is still empty.
**Today:** Close S1-10: test login and the error states properly (against my own mock API if Abdul Rehman Javaid's endpoints still are not there, and I will say so in the worklog), add the "role decides the portal" note from wireframe 01 and the rate-limit/disabled messages. Then start S1-11: forgot, reset, accept-invitation, OTP and invite-expired pages, built on the contract sections 3 to 5.
**Blockers:** None for the UI. Real end-to-end testing waits for Abdul Rehman Javaid's S1-03 and Javeria's S1-05/06/07.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the contract, it saved me a rewrite yesterday. Still need a yes on three things from my Day 1 asks: `/me` returns the user object directly (not `{user: ...}`), cookie name `tutomax_session`, and the tutor landing is `/teacher/dashboard`. If I do not hear otherwise I keep those assumptions. Also, for the idle timeout please send the `session_expired` code on the same 401, as the contract says, because my screen 07 depends on that exact code.
- to Javeria: your `sample_responses.json` uses FastAPI style `{"detail": "otp_invalid"}` and 200s, but Abdul Rehman Javaid's contract uses `{"error": {"code": ...}}`, 201/202 for some calls, `full_name` (you have `name`) and 422 for a wrong OTP. I am coding to the contract, not to the sample. Can you align your routers with contract sections 3 to 5 (or tell us at scrum if you want to change the contract)? Also the reset link: I expect `/reset-password?token=...` and `/invite/accept?token=...` in the emails.
- to Qurat ul Ain: I looked at your mock JSON, the shapes are fine for me. `/teacher/*` is still the placeholder in `src/App.tsx`, replace the element with your component whenever it is ready, and use `ROLE_HOME.tutor` (`/teacher/dashboard`) as the landing route.

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** Wrote Given/When/Then criteria for all 15 stories, my plan doc for the teacher models and dashboard, and the four mock JSON files for the teacher screens. No real code, because I was waiting for the S1-02 models.
**Today:** S1-12: Class, Session and Enrollment models in my own file plus the seed script (two academies, tutors, students, classes, sessions, enrollments), with tests. Then I start S1-13, the tutor API (schedule, session detail with roster, dashboard summary), as far as I get.
**Blockers:** None. Abdul Rehman Javaid's models are in, so I can write real code now.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the answers. Integer ids, `app.db.base.Base`, and `User` as `current_user` are all fine. I agree with 403 for another tutor's class and 404 for another academy, that is exactly what I wanted for acceptance criterion 3. Contract v0.2 does not break my plan. The only change I make is to rewrite section 6 (my section) once the API exists, because I want field names to match my mocks.
- to Javeria: understood, my seed users get `email_verified=True` and a hashed dev password so they can log in without the OTP step.
- to Maneeha: no worries about the placeholder, I will swap `/teacher/*` for my component on S1-14. The mock shapes stay as you saw them (`date`, `start_time`, `end_time`, `name`), I will make the API return exactly those so you can switch from mocks to the real thing later.
- to everyone (Product Owner decision): the minimum password rule in contract open question 1 is confirmed, 8+ characters with at least one letter and one digit. Parent and student landing at `/home` as a placeholder is fine for Sprint 1.

### Impediments raised (Scrum Master's list)
- None
