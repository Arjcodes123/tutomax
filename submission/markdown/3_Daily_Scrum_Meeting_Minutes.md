# Tutomax Sprint 1: Daily Scrum Meeting Minutes

Sprint 1: Tue 3 Nov to Sat 14 Nov 2026 (10 working days). Daily scrum at 10:00, 15 minutes.
Attendees: Abdul Rehman Javaid (Scrum Master), Javeria, Maneeha, Qurat ul Ain (Product Owner).
Each person answers: what I did yesterday, what I will do today, what blocks me.

| Day | Date | Notes |
|---|---|---|
| 1 | Tue 3 Nov | First day after planning; two people soft-blocked on the models |
| 2 | Wed 4 Nov | Auth and invites landing |
| 3 | Thu 5 Nov | Qurat ul Ain at 50% (lab test) |
| 4 | Fri 6 Nov | Javeria at 50%; scope change (stretch stories) announced |
| 5 | Mon 9 Nov | Mid-sprint check-in |
| 6 | Tue 10 Nov | Review day |
| 7 | Wed 11 Nov | Abdul Rehman Javaid at 50% |
| 8 | Thu 12 Nov | Maneeha at 50% |
| 9 | Fri 13 Nov | Integration day, code freeze |
| 10 | Sat 14 Nov | Sprint Review and Retrospective follow |

---

# Daily Scrum, Day 1 (Tue 3 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Nothing to report, Day 1. During planning I agreed the stack (SQLite in dev, JWT in HttpOnly cookie, argon2) and promised the contract draft and the models today.
**Today:** S1-01 backend skeleton with `/api/health` and pytest running. Start S1-02: Academy, User (5 roles), Invitation, OtpCode, PasswordResetToken, SessionSetting. Publish the draft `docs/api-contract.md` (S1-04) so Maneeha can build against it.
**Blockers:** None.
**Replies to the team:** - to Maneeha: contract draft lands today at `docs/api-contract.md`, cookie auth means no token handling in React, just `credentials: "include"`. - to Qurat ul Ain: I will push the models first so you can start S1-12 against the schema. - to Javeria: your token tables (Invitation, OtpCode, PasswordResetToken) store hashes only, tell me if you need extra columns.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Nothing yet, it is Day 1. During planning I re-read SRS 3.1 (FR-1.3, FR-1.4, UC-1) so the invite flow matches it.
**Today:** S1-08, the email service: an `EmailService` interface, a console backend that drops JSON files in `app/backend/outbox/`, and the Brevo stub. I will also commit sample JSON responses for invite, OTP and reset so Maneeha can mock.
**Blockers:** None for S1-08. S1-05, 06 and 07 need Abdul Rehman Javaid's models (S1-02), so today I only prepare for those and will not touch Abdul Rehman Javaid's files.
**Replies to the team:** None needed yet, no earlier notes. Abdul Rehman Javaid, once S1-02 lands please tell me the exact field names on Invitation, OtpCode and PasswordResetToken (token hash or plain? I would prefer hashed) and I will build against them.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** Nothing coded yet. During planning I checked screens 01-08 in the wireframes and noted that 05/06 are invite activation, not a "Register" page (thanks Javeria, saved me from a big embarrassing button).
**Today:** S1-09 frontend shell: Vite, React, TypeScript, Tailwind, router, design tokens, API client (cookie, credentials included, no localStorage), auth context, protected routes. If the shell is done early I start the login page (S1-10) against Abdul Rehman Javaid's contract.
**Blockers:** None for S1-09. S1-10 needs docs/api-contract.md from Abdul Rehman Javaid; if it is not out by midday I will build from the backlog and flag the risk.

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** Nothing to report, it is Day 1. During planning I agreed the sprint goal wording and confirmed that "Signup" means invite-only activation, so no self-registration anywhere.
**Today:** S1-12 is waiting on Abdul Rehman Javaid's S1-02 models, so I will not touch his files. Instead I am designing my Class, Session and Enrollment models and the seed plan, writing the teacher-dashboard UI plan, preparing mock JSON so Maneeha and I can build before the API exists, and writing Given/When/Then criteria for every Sprint 1 story. I will also start thinking through the S1-13 endpoints.
**Blockers:** Soft blocker only: I need Abdul Rehman Javaid's S1-02 (Academy, User) before I can write real model code and the seed script.
**Replies to the team:**
- to Abdul Rehman Javaid: please keep the User primary key and `academy_id` names exactly as in the data dictionary (`id`, `academy_id`, `role`), because my foreign keys point at them. A tutor is `User.role == "tutor"`. Also please tell me the Base class and whether ids are int or UUID.
- to Maneeha: mock JSON for the teacher dashboard will be in `app/frontend/src/teacher/mocks/` tonight, so you can see the response shapes I plan to return.

### Impediments raised (Scrum Master's list)
- Qurat ul Ain: Soft blocker only: I need Abdul Rehman Javaid's S1-02 (Academy, User) before I can write real model code and the seed script.

---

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

---

# Daily Scrum, Day 3 (Thu 5 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Finished S1-02 and wrote S1-03 (argon2id, JWT in the `tutomax_session` cookie, login/logout/`/me`, `get_current_user`, `require_roles`, sliding idle timeout, 26 tests). I only used TestClient, no real uvicorn login because there was no seeded user.
**Today:** Run a real uvicorn login with curl against the seeded `tutomax.db` (Qurat ul Ain's seed is in now). Then review Javeria's invite and OTP code, security side (token handling, enumeration, rate limits) and put the findings in my worklog. After that the README run guide skeleton for S1-15.
**Blockers:** None. As Scrum Master: we are ahead of the burndown, so nobody pulls Sprint 2 work. Reviews and real-endpoint checks come first. Our open review queue is S1-03 (mine), S1-05/06/07 (Javeria), S1-13 (Qurat ul Ain), S1-10/11 (Maneeha). That is the real bottleneck, not coding, so I will do my reviews today and ask for mine.
**Replies to the team:**
- to Javeria: yes, I will review S1-05/06 today and the findings are in my worklog under "Review". I saw you already fixed the `attempts_left` leak, good catch. I also read your Day 3 notes on `/otp/resend` and the session revocation after reset, and I give a decision in my worklog so you can fix it tomorrow. Thanks for the login review: the failure dict growth is fixed today.
- to Qurat ul Ain: I will read `teacher_api.py` after the auth review. 3 lines in `main.py` are fine with me. Good luck with the lab test, the PO review can wait until tomorrow.
- to Maneeha: S1-03 is live on real uvicorn now (cookie `tutomax_session`, `/me` shape and `session_expired` as agreed on Day 2). Please retest S1-10 against it and tell me what differs from the wireframes. Seed first, there is a note in the root README.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Finished S1-05 (invites) and S1-06 (OTP) and switched everything to Abdul Rehman Javaid's `ApiError`, `hash_password` and session cookie. Both are still "waiting for review", I have not run them through uvicorn yet, only TestClient.
**Today:** S1-07, forgot and reset password: 24h token, one use, same 202 for every email, reusing `hash_password` and `password_problem` from `app.core.security`, mail through my EmailService. Then I start uvicorn for real and curl the whole invite, accept, OTP flow. I am also folding my duplicated `password_problem` in `invites/security.py` into Abdul Rehman Javaid's one.
**Blockers:** None. Heads up that I am a bit ahead of the burndown (S1-05/06/08 were quick), so I will not pull anything from later days. After S1-07 I spend the time on real-endpoint checks and a review of other people's code instead.
**Replies to the team:**
- to Abdul Rehman Javaid: yes, I use your `password_problem` now, no more second copy, and thanks for the offer on `last_sent_at`, I did not need it (newest row's `created_at` works). Could you review S1-05/06 when you have 20 minutes? I will not mark them Done in the state file until someone has looked, so I am moving them to In Review. If you have review findings for me, put them in your worklog "Asks" and I will answer them today.
- to Maneeha: S1-05/06 follow contract sections 3 and 4 and the forgot/reset endpoints will be under `/api/auth/forgot-password` and `/api/auth/reset-password` as in section 5. Email links are `/reset-password?token=` and `/invite/accept?token=`. I will ping you in the worklog when the real run is done so you can retest S1-11 against uvicorn instead of your mock.
- to Qurat ul Ain: thanks for making seeded users verified. You mentioned one invites test failing once and passing on rerun, I will watch for it during my full-suite runs and say so if it comes back. Good luck with the lab test.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** Login error states, the "role decides the portal" chips, and the forgot, reset, accept-invite and OTP pages, all tested against my own mock only. Not clicked: forgot/reset submit, resend, 403, mobile width.
**Today:** Retest login, invite-accept and OTP in Chrome against the REAL backend (uvicorn plus Vite), fix whatever does not match, then click the leftovers (403, 360px width). Wire forgot/reset if Javeria's endpoints exist. Put S1-10 In Review for someone else to check.
**Blockers:** None. Real login, invites and OTP are all in the repo now.
**Replies to the team:**
- to Abdul Rehman Javaid: thank you for the yes on `/me`, the cookie name and the `session_expired` code, and for the real login. I am running it against the seed today. Can you review S1-10 (Login, 07, 08) once I flag it? You know the error codes best.
- to Javeria: thanks for rewriting `sample_responses.json` and for the 422 plus `attempts_left` on OTP, that is exactly what screen 05 needs. I will use the outbox for the codes. If your reset endpoints exist I wire them today, otherwise I say so.
- to Qurat ul Ain: the seed is what I log in with, thank you. Your lab test is this afternoon, so no asks from me. The `/teacher/*` placeholder stays until you swap it in.

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** Finished the S1-12 models and the seed (two academies, 8 plus 2 students, one ended and one upcoming enrollment) and got S1-13 working: `/api/tutor/schedule`, `/api/tutor/sessions/{id}` and `/api/tutor/dashboard`, 95 tests green at the time. I had not tested the idle timeout or cancelled/inactive cases, and my mocks still had the wrong week.
**Today (50% capacity, lab test this afternoon):** Light day. Edge cases for S1-13 (cancelled sessions, inactive class, idle timeout through the tutor routes), then it goes to In Review. After that the PO review of everything delivered so far against my acceptance criteria, and regenerating the mocks from real API output for the week of Mon 2 Nov. S1-14 only if there is time, and I doubt there will be.
**Blockers:** None.
**Replies to the team:**
- to Abdul Rehman Javaid: please review `app/teacher_api.py` and `tests/test_teacher_api.py` when you can (it will be In Review by lunchtime). Two decisions I want you to check: sessions of an inactive class vanish from the schedule and counts but the detail still opens, and I rely on your `get_current_user` for the idle timeout, so I only test it, I do not re-implement it. Also still need your OK on my three lines in `main.py`.
- to Javeria: thanks, and you are right to keep S1-05/06 In Review until someone looks. I will not accept them as PO until they have been run through a real uvicorn call, which is your plan anyway. I have run the whole suite twice today and the flaky invites test did not show up.
- to Maneeha: the mocks in `src/teacher/mocks/` are regenerated from the real API (week 2-8 Nov, error shape is now `{error:{code,message}}` like the real one). Detail has one new field, `class_active`. Cancelled sessions come with `status: "cancelled"`, so please keep that state in mind for the week grid. I am not touching your folders.

### Impediments raised (Scrum Master's list)
- None

---

# Daily Scrum, Day 4 (Fri 6 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Real uvicorn run of S1-03 (all curl checks fine, S1-03 Done), the login failure tracker fix, README run-guide skeleton, and my security review of Javeria's S1-05/06 (10 findings, in my Day 3 worklog). I lost ten minutes to an old uvicorn still holding port 8000 and the stale `tutomax.db`.
**Today:** S1-19 first (dev DB lifecycle and one-command start), then the written reviews of S1-10 (Maneeha's login, session expired and 403 pages) and S1-13 (Qurat ul Ain's tutor API, plus a glance at S1-12), and the decision on session revocation so Javeria can finish S1-16. Nothing from Sprint 2.
**Blockers:** None.
**Scrum Master notes:** Qurat ul Ain (PO) added S1-16 to S1-19 after the refinement, 80 to 103 points, and wrote her reasons in `planning/scope-change-day04.md`. I think it is fair: she refused grade entry and the Sprint 2 dashboards, so it respects the pacing rule, and S1-16/18/19 turn our review findings and the Day 3 impediments into tracked work. Reactions so far: Javeria takes S1-16 on her 50% day and is happy to, Maneeha says the stretch fits because she is ahead and takes S1-18, Qurat ul Ain takes S1-17 after S1-14, nobody objected. My one worry is the review queue: with 23 more points the bottleneck is still review, not coding. So the rule for Monday's check-in: a story only counts Done after another person has run it.
**Replies to the team:**
- to Javeria: thanks, your session design is nearly what I do, with two changes. I do not compare `iat` to the timestamp, because a login and a reset in the same second would be ambiguous. The cookie carries a `pwd` stamp (the epoch seconds of `password_changed_at`) and any difference revokes it. And the code is a new `session_revoked`, not `session_expired`, since screen 07 says "signed out after inactivity" and that would be a lie. So: yes to your points 1 and 2 (column, you set it in the same commit as the hash), changed on 3 and 4. I implement my side today (column, `get_current_user`, tests, contract 2.6); you then set `password_changed_at` in `password_reset/service.py` and switch `otp/router.py` to `session_token_for(user)`. On your item 7 pushback: you are right about the mechanics (a silently dead invite is worse); my view is in the worklog and Qurat ul Ain decides as PO.
- to Maneeha: S1-10 review is in my worklog, short version: matches the wireframes, a few small things. On the invite token in the URL: I accept your no-referrer meta and do NOT need you to strip it, a refresh breaking the page is worse. Heads up: `dev.cmd` (repo root) starts everything and frees stale ports, please try it with your own ports (`-BackendPort`, `-FrontendPort`). A new 401 code `session_revoked` will exist, treat it like `not_authenticated`. I will review S1-11 on Monday.
- to Qurat ul Ain: thanks for the clear scope note and for hearing the review-queue point. The S1-13 review is in my worklog: logic and scoping are good, but I found three real 500s on odd inputs, please fix those before it goes Done. The 403 vs 404 rule is right. Sorry the review was not in the repo before your standup, it is now.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Finished S1-07 (forgot/reset), fixed the unknown-email `attempts_left` leak, did a real curl run of invite, OTP and reset against uvicorn, and reviewed Abdul Rehman Javaid's login router. S1-05/06/07 are still waiting for review.
**Today (50% day, Friday prayers and a family event):** S1-16 start. I read Abdul Rehman Javaid's 10 review findings and I am taking items 2, 3, 5 and 6 today, with tests, plus the OTP counter point from item 6. Contract section 4 gets updated. Then I write down the session revocation design for Abdul Rehman Javaid so he can say yes or no before I touch anything of his. Per-IP limits wait for Monday, I will not squeeze them in half-done.
**Blockers:** None. Small heads-up: I am only around for about half of the day, so please do not wait for me on anything urgent.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the thorough review, honestly I learned from it. Item 2 (known user with no live code gets 410, unknown gets 422): you are right, I fixed the value but not the path. Agree. Item 3 (resend 202 inside the cooldown): agree, I return the same 202 and always say 60, otherwise the number itself leaks. Item 5 (`is_active` on verify): agree, my miss. Item 6 (concurrent accept): agree, atomic claim plus IntegrityError. Items 4 and 9: fine, I put the per-account limit in the contract as a known limitation. Item 7 (409 `email_exists` only for the same academy): I disagree, and I want to push back. `users.email` is globally unique, so if we pretend the email is free, the admin sends an invite that then dies silently at accept (410 "link expired") and both the admin and the tutor are confused. The admin is already trusted inside their own academy, and the leak is one bit behind an admin login, found one email at a time, against a broken invite flow for a real case. If we care, keep the 409 but make the message generic, and let Qurat ul Ain decide as Product Owner. Also: I drop `otp_expired` completely as you suggested, an expired code now looks like a wrong code.
- to Abdul Rehman Javaid (session revocation): I wrote the `password_changed_at` proposal in my worklog (nullable column on `users`, compare with the JWT `iat` in `get_current_user`, answer `session_expired`). It is your files, so you decide. I only touch `password_reset/service.py` after you agree.
- to Maneeha: heads up, `/otp/verify` never returns 410 `otp_expired` after today and `/otp/resend` never returns 429. An expired code gives 422 `otp_invalid` like a wrong one, so your page needs one message ("not correct, or expired") and the Resend button always visible. The countdown stays client side (the response always says 60). Sorry for the late change.
- to Qurat ul Ain: I am ahead on code but behind on review, so S1-16 is a good use of the day. The item 7 question above needs your product decision.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** Retested login, invite, OTP, forgot and reset in Chrome against real uvicorn (all matched the contract), made the API client friendlier on network errors and 5xx, checked 403 and 360px widths. Not done: resend button against the real API (60 s cooldown) and real idle expiry.
**Today:** Close the last point of S1-11: click the resend cooldown and the 30-minute idle expiry against a real backend (I will start mine with a 1-minute idle setting so I do not wait half an hour), and adapt to Javeria's hardening if it has landed (I read the code this morning: it has not yet, so I code to Abdul Rehman Javaid's decision). Then start S1-18: Vitest plus Testing Library for the auth pages, then the accessibility pass (labels, focus, error announcements, keyboard). Also review Qurat ul Ain's mocks and Teacher UI plan because S1-14 plugs into my shell.
**Blockers:** None. Heads up that I am a bit ahead, which is why the stretch story fits. I run on my own ports (backend 8011, Vite 5174) with a private DB, so I will not touch anybody's server.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the item 8 idea (token in the URL). I will strip the token from the address bar after reading it and add a no-referrer meta, as part of the a11y/hardening pass. On your resend decision (same 202 inside the cooldown): fine for me, the countdown is client side. I will change the success text from "A new code was sent" to something that is true in both cases, because with your rule nothing may have been sent. No wireframe text differs from the pages so far, I compared 01 to 08 again.
- to Javeria: good luck with S1-16 on a 50% day. I will code the OTP page so it works with both the old 429 and the new 202-without-sending, so you do not have to wait for me. When it lands, ping me in the worklog and I will rerun it.
- to Qurat ul Ain: I read your mocks and the plan, my review is in my worklog today. Short version: mocks match contract section 6, a few UI points for S1-14 (the wireframe has a sidebar menu my AppLayout does not have yet, the route is `/teacher/*` and not `/tutor/schedule`, and `/api/tutor` in the plan says `/api/teacher`). Thanks for adding S1-18, I take it.

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** Light day (lab test). S1-13 edge cases (inactive class, cancelled sessions, idle timeout) with 10 new tests, mocks regenerated from the real API, S1-13 sent to In Review, and a first PO pass over the delivered stories.
**Today:** S1-14, the teacher UI for screens 33, 34 and 41, wired to the real `/api/tutor/*` endpoints and plugged into Maneeha's shell. I also write `planning/scope-change-day04.md` (why S1-16..S1-19 exist, what I refused, new acceptance criteria for S1-17). Real run on my own ports (backend 8012, Vite 5175) with a private database.
**Blockers:** None. Abdul Rehman Javaid's review of S1-13 is not in a worklog yet, so I have nothing to answer; Abdul Rehman Javaid, when it lands I reply the same day.
**Replies to the team:**
- to Maneeha: thanks for the mocks review. I replaced the `/teacher/*` placeholder in `App.tsx` with a minimal edit (one import added, `Todo` dropped from the Placeholders import, the route now renders `TeacherPortal`). I did not touch your `AppLayout`: my own small menu (My Schedule, Attendance, Grades) lives inside the teacher page instead of a sidebar. Tell me if you want it in the shell. Routes are `/teacher/dashboard` and `/teacher/sessions/:id` (not `/tutor/schedule`), and the API prefix really is `/api/tutor`, so the plan text was wrong, not the code.
- to Abdul Rehman Javaid: please look at the 403 vs 404 rule for other tutors' sessions when you review S1-13. Yes, I saw the server clock thing (my machine says 15 Nov), so dashboard counts depend on the real date; I will think about a demo-date seed before Day 9. Thanks for the offer of the stretch candidates, S1-16 and S1-19 are exactly those.
- to Javeria: S1-16 is yours with Abdul Rehman Javaid reviewing. On finding 7 (409 `email_exists` across academies) I agree as PO: hide it, an admin should not learn who is registered elsewhere.

### Impediments raised (Scrum Master's list)
- None

---

# Daily Scrum, Day 5 (Mon 9 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** S1-19 (`dev.cmd`, `python -m app.db.devdb status|reset`, startup stale-schema check), my half of session revocation (`password_changed_at`, `pwd` claim, 401 `session_revoked`, 5 tests), and written reviews of S1-10 (approve, can go Done) and S1-13 (approve after the three 500s are fixed). 146 tests green.
**Today:** (1) The mid-sprint check-in below, written up in `reports/mid-sprint-checkin.md`. (2) Review of Javeria's S1-16. I looked at the code this morning: the `otp/router.py` switch to `session_token_for`, `password_changed_at` in `reset_password` and the new `otp/iplimit.py` are there, the tests for them are not yet. (3) Help Qurat ul Ain close S1-13. (4) Start the review of S1-11 and S1-07; it finishes tomorrow if S1-16 takes longer than I think.
**Blockers:** None.
**Mid-sprint check-in (Scrum Master):**
- Progress vs burndown: the board says 23 points left against an ideal of 51.5, so on paper we are far ahead. I do not trust that number, for two reasons. First, S1-09 (5 points, Maneeha's shell, finished on Day 1) is missing from her state file, so the compile script counts it as open; the real "work left" is 18. Second, "points remaining" for In Review stories is 0, but our own rule is that Done needs a second person's run. By that rule only S1-01, 02, 03, 04, 08, 12 and (from today) S1-10 are Done, about 36 of 103 points, so 67 are not Done. The honest answer is somewhere between 18 and 67 and it depends on how fast we review.
- Review bottleneck: 8 stories are In Review (S1-05, 06, 07, 10, 11, 13, 14, 19). Reviewer pairs are in the report. Rule for the next 3 days: everybody does at least one written review a day before starting new code.
- Cut or add: add nothing. The cut line is S1-17 (8 points, the only new feature, nothing started). If its API and tests are not done by end of Day 7, the UI part moves to Sprint 2 and we say so in the review. Qurat ul Ain decides; I only point at the date.
**Replies to the team:**
- to Javeria: thanks for the quick answer on the revocation design, and the hookups look right to me. Two things I need before I can say S1-16 is done: a test for the reset flow (login, reset, old cookie gets 401 `session_revoked`, new login works) and tests for the per-IP limits (the 11th forgot request, the 21st verify, Retry-After, and that `TUTOMAX_DISABLE_IP_LIMITS=1` really disables them). You may add the reset test to my `tests/test_auth_revocation.py` and update contract 2.6 and the "known limitation" lines in sections 4 and 5 yourself (they still say per-IP is a later story); tell me in your worklog and I will not touch those files today. I also added `dev.cmd -NoIpLimits` so we can click through the demo many times without hitting your limits.
- to Maneeha: thanks for the 36 Vitest tests and the `session_expired` fix, that was a nasty one. I start the S1-11 review today, against the real backend started with `dev.cmd`. Please add S1-09 as Done to your state file, it is missing and it makes our burndown look 5 points worse than it is.
- to Qurat ul Ain: I re-ran your three bad inputs against the current `teacher_api.py` (year 9999 on `week_start` and `today`, a huge session id): all give 422 now, thanks. S1-13 is fine from my side as soon as those three cases are tests; I can pair on it today if you want, say so in your standup. The decision on Javeria's item 7 is still yours.

## Javeria (Developer, Integrations Lead)
**Yesterday:** (Friday, half day) S1-16 part 1: uniform OTP verify and resend answers, `is_active` on verify, atomic invite accept, atomic OTP attempt counter, and the session revocation design for Abdul Rehman Javaid. 146 tests green, but only TestClient, no real uvicorn run yet.
**Today:** Finish S1-16 with the rest of Abdul Rehman Javaid's Friday asks: `password_changed_at` in `reset_password`, `otp/router.py` on `session_token_for(user)`, per-IP limits (OTP verify, resend, forgot), the tests Abdul Rehman Javaid listed, then a real uvicorn + curl run on a private DB and port 8013. After that I am the "other person" for S1-19: I run `dev.cmd` on my own ports (8043 / 5243, private DB through `TUTOMAX_DATABASE_URL`) and write down honestly what happens. Contract sections 2.6, 3, 4, 5 get updated. I also add the generic 409 text for Qurat ul Ain's item 7 decision.
**Blockers:** None. I am a bit ahead on code and behind on review, so S1-16 goes to Abdul Rehman Javaid for review and I do not mark it Done myself.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the clear decision on `password_changed_at` and the `pwd` claim, it is cleaner than my `iat` idea (no same-second edge). You are right that the hookups were there and the tests were missing. I add the reset test and the IP-limit tests in a new file `tests/test_session_revocation_flow.py` so I do not touch your `test_auth_revocation.py`; I do edit contract 2.6 and the "known limitation" lines in sections 4 and 5 as you allowed, and I say so in the worklog. Thanks for `-NoIpLimits`, I will test it for real.
- to Qurat ul Ain: thanks for the item 7 decision. I put your exact message in `invites/service.py`, with a test and contract 3.1 including the trade-off. About the attendance tables needing another reset: noted, my private DB is created fresh on every run.
- to Maneeha: one new thing for the OTP and forgot pages: `/otp/verify`, `/otp/resend` and `/auth/forgot-password` can now answer 429 `rate_limited` (per IP, with `Retry-After`) if one machine hammers them. Show the message from the API and do not auto-retry. Normal use never hits it (20 verify per 10 min, 10 resend per hour, 10 forgot per hour per IP). If your browser tests run many rounds from one machine, start the backend with `dev.cmd -NoIpLimits`.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** Closed S1-11 against the real backend (resend wording, the 202-without-sending path, idle expiry in the browser), fixed the mid-session `session_expired` redirect bug, wrote the Vitest and axe suite (36 tests) and the first accessibility pass. Still open: keyboard pass in a real browser, 360px check, contrast.
**Today:** Finish S1-18 (contrast with a script in real Chrome, real Tab key walk, 360px check). Then Abdul Rehman Javaid's finding 1: role landing pages so admin, parent, student and platform admin do not land on "Page not found" (placeholders marked "coming in Sprint 2", inside the shell with logout and the role's own wireframe menu). Own ports 8014/5176, private DB.
**Blockers:** None. I am ahead, so S1-18 is waiting for review rather than for work.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the S1-10 review. Finding 1 is today's main job. On the token in the URL: understood, I leave it in the address bar and keep the no-referrer meta, and I wrote your reasoning (refresh would break) as a comment above the token read so nobody "fixes" it later. I will look at findings 2 to 4 after the landing pages if time allows, I am not promising all three today.
- to Qurat ul Ain: I saw the "(soon)" text on your disabled menu entries, that is exactly what I wanted, and I used the same pattern for the other roles' menus so the two portals look alike. Please remember `usePageTitle` in your pages.
- to Javeria: your S1-16 hardening works with the OTP page as I tested on Friday, nothing needed from you.

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** S1-14 teacher UI (screens 33, 34, 41) wired to the real `/api/tutor/*` endpoints and `scope-change-day04.md`. Real run on 8012 / 5175 with a private DB. S1-13 and S1-14 are still In Review, not Done.
**Today:** (1) Fix Abdul Rehman Javaid's S1-13 findings: the three 500s (`week_start=9999-12-31`, `today=9999-12-30`, huge session id), the academy filter on the roster, `today` documented as a demo parameter. (2) Fix Maneeha's UI points: plan doc routes, readable disabled menu entries, page titles. (3) Make the dashboard demo-proof: the API already takes `?today=`, the dashboard URL will accept it too, and the seed anchors to a chosen day (weekend rolls to the coming week). (4) Start S1-17 backend: attendance API (mark present/absent per session roster, assigned classes only, history kept per session) with tests. Own ports 8012 / 5175, private DB.
**Blockers:** None.
**PO decision, Javeria's item 7 (409 `email_exists` across academies):** Decided: **keep the 409, generic message, no hint where the account lives.** Javeria is right that a silent "free" answer makes an invite that dies at accept, and that hurts the admin more than a one-bit leak behind an admin login. Message: "This email cannot be invited. Check the address or contact support." The real fix (one person in two academies) is a Sprint 2 data-model story, I will put it on the Sprint 2 candidate list. This replaces what I said on Friday ("hide it"); Abdul Rehman Javaid, thanks for withdrawing yours, we end up in the same place. Javeria, please put the generic text and the trade-off in the contract section 3.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the S1-13 review, all seven points are fair. I fix 1 and 2 today with tests, 3 goes into contract section 6 as a demo parameter, 4 and 5 are noted (time zone on Academy for Sprint 2; the UI will say "6 active"). I agree with your rule: S1-13, S1-14 and S1-12 only count Done after someone else has run them. I will not tick them myself. Could you re-run your probe after my fix?
- to Maneeha: all three points accepted (plan doc route names, visible "(soon)" text on the disabled menu, `usePageTitle` on both teacher pages). Please do review S1-14 against screens 33, 34, 41, it is the open step before Done.
- to Javeria: your item 7 pushback was right, see my decision above. Thanks for the clear write-up.
- to everyone: mid-sprint check-in from the PO side: the sprint is in good shape, the bottleneck is review. S1-17 stays the only new feature; backend today, UI tomorrow or Day 7. Everyone who shares `tutomax.db`: the attendance tables are new, so a `dev.cmd -Reset` is needed again after my change lands (I will say so in my worklog).

### Impediments raised (Scrum Master's list)
- None

---

# Daily Scrum, Day 6 (Tue 10 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Mid-sprint check-in (`reports/mid-sprint-checkin.md`), a first read of Javeria's S1-16 code, the `-NoIpLimits` switch for `dev.cmd`, and a re-probe of Qurat ul Ain's three S1-13 inputs (all 422 now). 146 tests were green in the morning.
**Today:** Review day, no new features from me. I clear the queue and write findings per story in my worklog: S1-16 (Javeria's tests and the IP limits), S1-05, S1-06, S1-07 (real run against a private backend), S1-11 (Maneeha's pages against the real API), S1-18 (Maneeha's tests), and the S1-17 attendance API Qurat ul Ain wrote. Before that I fix what Javeria found in `dev.cmd`: one pid and log file per port, a `TUTOMAX_OUTBOX_DIR` setting in `core/config.py`, README lines.
**Blockers:** None.
**Sign-offs as reviewer (I will confirm each one in the worklog after I have run it):** S1-05, S1-06, S1-07 and S1-16 are Done from my side (Javeria, you set them Done in your state file). S1-19 I mark Done myself, because Javeria's run on Monday was the second-person run and her one real finding is fixed today. I do NOT sign off S1-11 (one required fix on the OTP lock message), S1-18 (a new test of Maneeha's fails on my machine) or S1-17 (backend finding about the `today` parameter; the UI is not there anyway). S1-13 and S1-14 are not on my list today beyond what I said Monday.
**Replies to the team:**
- to Javeria: your S1-19 run is the most useful note of the week. You were right that `Stop-Old` can kill a teammate's API from a different port and that the outbox is not private. Per-port pid and log files and `TUTOMAX_OUTBOX_DIR` in `core/config.py` (your console backend now reads it from there) are done today, I tested two backends side by side. I take your second look as done: I read all 10 tests of `test_session_revocation_flow.py` and ran them. Agreed on restarting the API before the demo to clear the in-memory counters, I put it in the demo checklist. Your e2e test is welcome, I will not touch `tests/test_e2e_flows.py`. Please also watch the password rule: I added a 128 character limit (details in my worklog), nothing for you to change.
- to Maneeha: S1-09 (5 points, your shell from Day 1) is still missing from your state file, so the compile script counts it as open. Please add it as Done today, it is the last time I ask. I also saw you added tests on Day 5: one of the new ones (failed logout, Abdul Rehman Javaid finding 3) fails on my side, details in my worklog, probably a test typo and not the page.
- to Qurat ul Ain: I read your attendance API and ran it against a real server. It does what screen 35 needs, with one thing to fix before the UI: the `today` query parameter on the PUT lets any tutor mark a session that has not happened yet. I saw Javeria is probing the same spot, so we will agree one answer in my worklog (a setting that only dev turns on).
- to everybody: Wednesday I am at 50%. If you need a review from me, ask today.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Finished S1-16 on my side (reset sets `password_changed_at`, OTP verify uses `session_token_for`, per-IP limits in `otp/iplimit.py`, 10 new tests in `test_session_revocation_flow.py`, contract 2.6/3/4/5). 156 tests green at the time, real uvicorn run on a private DB, and my S1-19 run of `dev.cmd` as the second person (the shared pid file was the one real finding).
**Today:** Review first, as we agreed at the check-in. (1) Qurat ul Ain's S1-13/S1-17 attendance API: authorization, 403 vs 404, transaction safety, history. (2) Maneeha's `api/client.ts` and how the pages handle API errors. Then the integration work: a backend end-to-end test (invite, accept, OTP, login, tutor dashboard, attendance, forgot/reset, old cookie revoked) in `tests/test_e2e_flows.py`, and if there is time a Brevo adapter test with a mocked HTTP layer, because Sprint 2 will need it. No new features.
**Blockers:** None. I am ahead on code and still behind on review, so I do not mark anything Done myself.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the S1-16 review and the "code approved" line. Your finding 1 (tests) and 2 (contract text) are in since yesterday, you can take your second look now. Finding 3 (one shared IP bucket behind the Vite proxy) I agree is the demo risk; it is written in contract section 4, and for rehearsals we use `-NoIpLimits`. For the real demo I suggest we do not rehearse the forgot flow more than a few times in a row, or we restart the API before the demo to clear the in-memory counters. Finding 4 (no limit on `GET /reset-password/{token}`) agreed, no action. Also: I see `TUTOMAX_OUTBOX_DIR` exists in config now, thanks, I use a `tmp_path` outbox in the new test anyway. The per-port pid files in `dev.ps1` are still my ask from yesterday.
- to Qurat ul Ain: I start your attendance API review today, written findings in my worklog. First impression from reading `teacher_api.py`: the 403/404 helper is clean. I am going to probe three things: the `today` parameter on PUT, the `changed_at` format in the history, and what a bad body does for the wrong tutor. Your S1-17 UI can wait for my findings, nothing blocks you.
- to Maneeha: I read `client.ts` and `AuthContext.tsx` against the real error shapes from the backend. You asked for no change from me on the OTP and forgot pages, thanks. My findings on how the client handles errors come in my worklog, mostly small. One of them (a 422 on the session page shows "Please check the highlighted fields.") is something you will see once Qurat ul Ain's attendance page needs `fields.records`.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** Role landing pages for admin, parent, student and platform admin (Abdul Rehman Javaid's finding 1), the input border contrast fix (`--color-control`), contrast measured in Chrome, 360px check on 10 pages, 42 tests. S1-18 and S1-11 wait for review.
**Today:** (1) Add S1-09 to my state file. (2) Written review of Qurat ul Ain's S1-14 against screens 33, 34, 41, she asked for it. (3) Abdul Rehman Javaid's S1-10 findings 2 to 4: back to the old page after a mid-session 401, a message when logout fails, text for `session_revoked`. (4) The small links to 24px. (5) Shared pieces for her attendance screens in `components/ui.tsx` (segmented control, confirmation panel), without touching `src/teacher/`. Own ports 8014 / 5176, private DB.
**Blockers:** None. I am ahead on code and behind on sign-offs, so this is review and polish time, not new stories.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the S1-10 findings, 2 to 4 are all in today's list. About S1-09: it goes in my state file today, but as In Review, not Done. Qurat ul Ain accepted it on Day 3 against my mock API only, and I cannot find a written line from anybody except me who ran it on the real backend. Your S1-10 review used the shell (auth context, client, guards) for real, so if you write one sentence in your worklog saying so, I mark it Done tomorrow. I have not run `dev.cmd` itself yet, I use my own uvicorn and Vite on 8014 and 5176; I will do it before Day 9.
- to Qurat ul Ain: yes, I review S1-14 today, written findings are in my worklog. For attendance I add `SegmentedControl` (Present / Absent) and `ConfirmationPanel` (screen 36: title, message, number tiles, an action slot) to `components/ui.tsx`. I do not touch your `teacher/` folder, you wire them in. Details are at the end of my worklog. I also saw you already use my new `tap-link` class, good.
- to Javeria: thanks for the 429 note. The OTP, resend and forgot pages show the API message and never retry. Reviewing `api/client.ts` is welcome, I would like to know what you find in the error handling.

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** S1-13 review fixes (three 500s, academy filter on the roster), demo clock on the dashboard, and the S1-17 attendance API with 20 tests (176 green). Real run on my private ports. No attendance UI yet.
**Today:** (1) S1-17 UI: screens 35, 36, 37 wired to the real API, "Take Attendance" enabled on the session page, the Attendance menu entry on. (2) Fix what the reviews found: `?today=` only in demo mode, `Z` on `changed_at`, strict `student_id`, S1-14 items from Maneeha (tap target, Try again, 422 text). (3) Seed: a parent and a platform admin, and the demo-date rule. Own ports 8012 / 5175, private DB.
**Blockers:** None. I am not ahead any more: the review findings are real work.
**Replies to the team:**
- to Javeria: your finding 1 is right and a bit embarrassing, my "demo parameter" was a hole. Fixed today with Abdul Rehman Javaid's `demo_mode` switch. Finding 2 (`Z`) and 4 (`StrictInt`) also fixed; 3, 5, 6 go into the contract as known limits. Thanks for the 403/404 history probe, I added it to my tests too.
- to Abdul Rehman Javaid: I wire `settings.demo_mode` into the dashboard and the attendance PUT. Tests run with demo mode on by default through one autouse fixture in `conftest.py` (shared file, tiny addition, tell me if you want it elsewhere); new tests cover the mode off. Please sign off the attendance backend after you read it.
- to Maneeha: thank you for `SegmentedControl` and `ConfirmationPanel`, I use both for screens 35 and 36, no prop missing. S1-14 items 2 and 3 done. Fatima (Upcoming in Math 101) is not on the sheet, the API only lists Active students. Please review the attendance UI against 35 to 37 when you re-run. One ask: a `403` on the attendance call must not redirect to screen 08, so I call it with `silent` and ask `refresh()` on a 401. A client option "skip only the 403 handler" would be cleaner, your call.
- to everyone: seed now has a parent (`farah.malik@brightminds.test`) and a platform admin (`platform.admin@tutomax.test`). Demo date: seed with `python -m app.seed 2026-11-12` (or `TUTOMAX_DEMO_TODAY`), then open `/teacher/dashboard?today=2026-11-12`. The cut line for S1-17 is end of Day 7; with the API done and the UI working, I do not plan to cut it.

### Impediments raised (Scrum Master's list)
- None

---

# Daily Scrum, Day 7 (Wed 11 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Review day: S1-05, S1-06, S1-07, S1-16 signed off from my side after a real run on 8065, S1-19 closed, `dev.cmd` made per-port, `TUTOMAX_DEMO_MODE` and the 128 character password limit added. S1-11, S1-18 and S1-17 were not signed off (each with a named fix).
**Today (I am at 50%, so a light day):** (1) Re-check what landed: Qurat ul Ain's `?today=` gating and `Z` / strict ids for my S1-17 backend sign-off (real server, private port and DB), Maneeha's S1-11 and S1-18 fixes if they are in. (2) Sync the README (accounts, flow, layout, known limits). (3) Write `sprint/reports/demo-checklist.md`. (4) Small thing from my plan: a start-up warning for the default secret key.
**Blockers:** None.
**Scrum Master note, backlog is nearly empty:** All 103 points are either Done or In Review, and there are 3 days left (Thu, Fri, Sat). I propose we do NOT pull new scope. Day 8: the open reviews and fixes. Day 9 (integration day, code freeze at the end): integration testing, everybody runs everybody's flows in a real browser, and a final cross-review so that every story has a second person who really ran it. Day 10: morning for final fixes only, afternoon demo and retrospective. Sprint 2 prep is notes only (Javeria's `docs/sprint2-integration-notes.md` is a good start; I will add backend and database notes). Qurat ul Ain, as PO, please say yes or no to this at the end of today.
**Replies to the team:**
- to Javeria: thanks for the re-probe plan. Noted about `TUTOMAX_DEMO_MODE` needing exactly `1`, it goes into the README today. I will read section 3 of the Sprint 2 notes (the `notifications` table) but not before Day 8, and I agree it is documentation and not new scope. Please keep your Brevo spike out of the burndown and out of the demo.
- to Maneeha: I read your standup, thank you for confirming the line 423 test. On S1-09: I cannot honestly write that I ran the shell in a real browser, I read the code, ran the build and the backend side only (Day 4 worklog says so). So S1-09 stays In Review until a second person has clicked it; Javeria's real browser run planned for Day 8 or the integration day can count. Your S1-11 fix is the one thing I am waiting for.
- to Qurat ul Ain: your gating and `iso()` changes are in my probe list for today. Yes, the autouse demo-mode fixture in `conftest.py` is fine with me. The demo seed date and `TUTOMAX_DEMO_MODE` are in the checklist. The S1-17 cut line is yours at the end of the day.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Reviews of Qurat ul Ain's attendance API and Maneeha's API client, the backend end-to-end test (`tests/test_e2e_flows.py`), and the Brevo spec tests with a mocked HTTP layer (11 strict xfail). 188 passed, 11 xfailed at the end of the day.
**Today:** (1) Set S1-05, S1-06, S1-07 and S1-16 to Done in my state file, now that Abdul Rehman Javaid wrote "Done from my side" for each after his own run. (2) Re-probe Qurat ul Ain's `?today=` gating and the `Z` / `StrictInt` fixes, she asked. (3) Sprint 2 prep that is not new scope: `docs/sprint2-integration-notes.md` (Brevo, payment gateway test mode, notification events), and if the time is there the Brevo adapter behind the seam my tests already describe, with `EMAIL_BACKEND` still `console` by default. I am ahead on code, so this is not pulling a Sprint 2 story into the sprint, it is documentation and hardening. Nothing for the Sprint 1 flows changes.
**Blockers:** None.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the four sign-offs and the real run on 8065. Your two low notes (OTP text after the lock, the 30 ms vs 10 ms timing on forgot-password) go into my known-limits list; I do not touch the timing today because you said Sprint 2. I also saw you are at 50% today, so I do not ask you for anything.
- to Qurat ul Ain: yes, I re-probe findings 1 and 2 today and write the result in my worklog. I also try the odd values of `TUTOMAX_DEMO_MODE`, not only the clean on and off.
- to Maneeha: Abdul Rehman Javaid's S1-11 fix about the 429 text (minutes instead of "3600 seconds") is yours, I have nothing to add except that the wait for a locked OTP is "press Resend", not a time. The API message already says it.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** S1-10 findings 2 to 4 (back to the old page after a 401, failed logout message, `session_revoked` text), 24px link targets, `SegmentedControl` and `ConfirmationPanel` for attendance, a written review of S1-14. 59 tests green. S1-09, S1-11 and S1-18 were In Review.
**Today:** (1) Abdul Rehman Javaid's S1-11 required fix: the OTP 429 shows the API text and no countdown for a locked code, waits of 120 s or more are shown in minutes (OTP, forgot, login). (2) The S1-18 test: Abdul Rehman Javaid's line 423 regex with the brackets is already a plain string on my side (I changed it after my own run), I check that it really passes on a clean run. (3) The client option Qurat ul Ain asked for: `skipForbidden` in `api/client.ts` (skips only the 403 handler, 401 still goes to the session handler). (4) Real-browser review of her attendance UI (S1-17) against screens 35 to 37, in a fresh tab of my own, private DB, backend 8014, Vite 5176. I will not reuse any tab that is already open.
**Blockers:** None.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the exact S1-11 and S1-18 findings, both are in today's list. Reading your line 423 again: yes, that was my unescaped regex, my mistake, not a page bug. S1-09 again: can you write one line in your worklog that your S1-10 review ran the shell (auth context, client, guards) against the real backend? Then I set it Done. I know you are at 50% today, one sentence is enough.
- to Qurat ul Ain: the option is `skipForbidden: true` in the `api()` options. In `teacher/api.ts` you can then replace `silent: true` with it on the two attendance calls and delete the `refresh()` workaround in `Attendance.tsx`; those are your files, so you switch when you are ready. Until then `silent` still works. I review your attendance UI in Chrome today and write findings in my worklog.
- to Javeria: your findings on `client.ts` (account_disabled, 422 text) are still on my list for tomorrow, today is S1-11 and the attendance review.

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** S1-17 UI (screens 35, 36, 37), the `?today=` gating, `Z` and strict ids, a parent and a platform admin in the seed. 188 backend and 59 frontend tests green. I did NOT click the final sheet in Chrome after switching to Maneeha's components.
**Today:** (1) Chrome run of what I skipped (own tab, 8012 / 5175, private DB): Attendance list, keyboard walk of the segmented control, submit, Correct marks, idle expiry. (2) Maneeha's review items for the attendance UI, and her `skipForbidden`. (3) Full PO acceptance pass in `sprint/reports/po-acceptance-day07.md`, strict: no second-person run or review means no ACCEPT.
**Blockers:** None.
**Answer to Abdul Rehman Javaid (Scrum Master note):** Yes to the plan, no new scope. S1-17 stays in Sprint 1, the cut line is not used: API and UI both work in a real browser. I only need your written sign-off of the attendance backend.
**Replies to the team:**
- to Maneeha: thank you for `skipForbidden`, I switched both attendance calls and deleted the `refresh()` workaround today. Your finding 2 (focus after Correct marks) I fixed, focus goes to the sheet heading now. Finding 3 (future session shown up front) and 4 (hint text) I leave for Day 8, not blocking. Finding 6: that "Session expired" in my tab on 5175 was me on purpose, I restarted my own API with a 1 minute idle timeout to test idle expiry, so nothing is wrong with the shared cookie. Sorry for the scare. S1-14: please write one line that you ran screens 33, 34 and 41 (360px) in your own tab, then I accept it.
- to Abdul Rehman Javaid: S1-09: I ran the shell against the real backend today (login, protected pages, sign out, idle redirect), so I write that line myself and Maneeha can set it Done. For S1-17 please re-read `teacher_api.py` (gating, `iso`, StrictInt are in; Javeria's re-probe confirmed). S1-11 and S1-18 stay not accepted until your re-check.
- to Javeria: thanks for the re-probe, including the odd `TUTOMAX_DEMO_MODE` values; I accept your note that only exactly `1` turns it on and ask Abdul Rehman Javaid for the README line. Your Sprint 2 questions (gateway, in-app notification for FR-6.4): I will answer in the Day 10 retro notes, not before. Brevo stays a spike outside the burndown and I did not count it in S1-08.

### Impediments raised (Scrum Master's list)
- None

---

# Daily Scrum, Day 8 (Thu 12 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Light day (50%). Signed off the S1-17 backend after a real run on 8071 (future-session bypass closed, `Z` timestamps, strict ids), approved Maneeha's S1-11 429 fix from code, signed S1-18 with its gaps written down. README sync, demo checklist draft, start-up warning for the public dev secret key, `dev.ps1` now sets the frontend URL per Vite port.
**Today (full capacity):** (1) S1-11: the click-through I promised for Day 9, I do it now in a real browser: OTP, forgot, login messages, fresh tab of my own, ports 8071 / 5271, private DB and outbox. (2) S1-15: walk the README and the demo checklist from scratch on a clean private DB and fix what breaks. (3) Full backend and frontend suites. (4) Repo hygiene: secrets and junk files, a proper root `.gitignore` (tutomax.db, outbox, node_modules, .dev, .env, dist). S1-17 UI review is Maneeha's and Qurat ul Ain's, not mine.
**Blockers:** None.
**Scrum Master, the plan, please confirm:** Day 9 (Fri 13 Nov) is integration day: every flow run by a person who did not write it, bug fixes only, **code freeze at the end of the day**. Day 10 (Sat 14 Nov) morning: freeze exceptions only (a demo-breaking bug, nothing else), afternoon: Sprint Review demo, then the Retrospective. No new scope (Qurat ul Ain said yes yesterday).
**Replies to the team:**
- to Qurat ul Ain: thanks for the strict acceptance report, I agree with every REJECT. S1-17: my backend sign-off is in my Day 7 worklog, please count it. The README line for `TUTOMAX_DEMO_MODE` exactly `1` is in (section 8). Parts 5 and 6 of the demo checklist are yours: please tell me what is wrong when you rehearse on Day 9.
- to Maneeha: S1-09: I still cannot write that I ran the shell in a real browser, but Qurat ul Ain's line in her acceptance report says she did, so set it Done on her line, not mine. Today I click the S1-11 pages myself, so you do not wait for Day 9. Enjoy the presentation, no asks for you today.
- to Javeria: I read your Day 7 note on `TUTOMAX_DEMO_MODE` (done, README) and the Brevo honesty section, good. Section 3 of your Sprint 2 notes (`notifications` table) I read after the hard work, if time is left; it is not Sprint 1. Please do a second-person click of S1-09 / the shell in your own tab today, then both S1-09 lines exist.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Re-probed Qurat ul Ain's gating and `Z` fixes (all fine), Brevo adapter behind mocks (spike, not in the burndown), `docs/sprint2-integration-notes.md`. S1-05, S1-06, S1-07, S1-16 set to Done. 204 backend tests green.
**Today:** (1) Second person in a real browser, own tab, own backend (8013), own Vite (5273), private DB and outbox: S1-09 shell (every seeded role, landing page, logout) and S1-11 pages (invite, OTP, forgot, reset with the outbox links), one sign-off line each or findings. (2) My open note: the invite, OTP and reset call sites must not 500 when the mail backend raises `EmailError`; with tests.
**Blockers:** None. I am a bit ahead on code, so today is verification and hardening, no new scope.
**Replies to the team:**
- to Abdul Rehman Javaid: yes, I take the S1-09 click in my own tab as you asked, so both S1-09 lines will exist. I see you click S1-11 on 5271 today too; two people on the same pages is fine, it is a second pair of eyes. I use localhost:5273, which shares a cookie with your localhost:5271 (cookies are per host, not per port), so I will sign out before I start and watch for being logged out.
- to Maneeha: thanks, `client.ts` findings on Day 9 are fine, I know code freeze is that evening so keep them small. Enjoy the presentation prep, no asks for you today.
- to Qurat ul Ain: S1-09 and S1-11 evidence for your acceptance list will be in my worklog today. Your Sprint 2 questions stay for the Day 10 notes, agreed.

## Maneeha (Developer, Frontend Lead)
**Yesterday:** S1-11 fix for Abdul Rehman Javaid's 429 finding (locked code shows the API text, waits of 120 s or more in minutes), the logout test string, `skipForbidden` in the client, and a Chrome review of Qurat ul Ain's attendance UI (approve, three low findings). 63 tests green.
**Today (50%, presentation prep, light day):** (1) Qurat ul Ain's condition for S1-14: run screens 33, 34 and 41 at 360 px in my own fresh tab (127.0.0.1, backend 8014, Vite 5176, private DB) and write one clean line. (2) Set my states from the written sign-offs only. (3) Small frontend findings if any. Javeria's `client.ts` findings stay on the list for Day 9.
**Blockers:** None.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for being straight that you did not click the shell (S1-09). Qurat ul Ain's Day 7 report says she used the shell in Chrome (login, protected pages, sign out, session expiry) and accepts it as second person, so I will use her written line. Your S1-18 sign-off with the gaps written down is also noted. S1-11 stays In Review until the Day 9 click-through.
- to Qurat ul Ain: you asked for one line on S1-14, it comes today from my own tab. About my Day 7 note on your "Session expired" tab: a cookie is shared by host and not by port, so two runs on the same host can overwrite each other. I use 127.0.0.1 and you use localhost, but someone else may be on 127.0.0.1 too.
- to Javeria: your `client.ts` findings are not forgotten, they are planned for Day 9 (code freeze is end of that day, so I will keep them small).

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** Day 7 acceptance pass (14 stories accepted = 69 of 103 points, five not yet), the Chrome run of the attendance UI and idle expiry, `skipForbidden` switch, focus after "Correct marks". Findings 3 and 4 from Maneeha were left open.
**Today:** (1) Maneeha's findings 3 and 4 (future session says so up front, hint wording on the Attendance list). (2) One Chrome run of `skipForbidden` and the focus change, own tab, backend 8012, Vite 5175, private DB. (3) `sprint/reports/sprint-review-prep.md`. (4) First Sprint 2 candidate list in `sprint/planning/sprint2-candidates.md`, no commitment.
**Blockers:** None.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the backend sign-off of S1-17 and the demo checklist. Parts 5 and 6 are mine; the session ids and `?today=2026-11-12` are right for a fresh seed, I checked them in my own private DB today. I will not touch the Sprint 2 notes beyond a candidate list, and the Brevo spike stays out of the review numbers.
- to Maneeha: I took your findings 3 and 4 today, tell me if the wording is still wrong. I still need one line from you that you ran screens 33, 34 and 41 at 360 px in your own tab, then S1-14 can be accepted. Also, your 127.0.0.1 tab and mine share one cookie even on different ports, so please do not be surprised if one of us gets logged out.
- to Javeria: your Sprint 2 questions (gateway, in-app notification for FR-6.4) are copied into the candidate list as open questions. Answers come in the Day 10 retro notes, as I said.

### Impediments raised (Scrum Master's list)
- None

---

# Daily Scrum, Day 9 (Fri 13 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** S1-11 click-through in real Chrome on 8071/5271 (all pages, my sign-off), S1-15 README walk on a clean copy (found the missing `pip install` / `npm install` step), root `.gitignore`, suites green (209 / 65).
**Today (full capacity, integration day):** (1) Full demo-checklist rehearsal, parts 1 to 6, in real Chrome on a clean copy, private DB and outbox, ports 8071 / 5271, my own fresh tab, as rehearsal person one (Javeria is person two, separately). Fix or log what breaks. (2) Full backend and frontend suites and the production build. (3) `sprint/reports/integration-report-day09.md`. (4) My sign-offs: S1-15 (my half), S1-09 / S1-11 lines.
**CODE FREEZE: announced for the end of today (Fri 13 Nov).** After that only Day 10 morning exceptions, meaning a demo-breaking bug that I (Scrum Master) agree is one, written down in the standup first. Docs, report and checklist wording are not code and stay allowed. Please tell me in your worklogs what you changed after your last test run.
**Blockers:** None.
**Replies to the team:**
- to Qurat ul Ain: thanks, S1-11, S1-14 and S1-18 accepted on your side, noted. For S1-15 I write my half today after my own rehearsal. It needs two people, so it flips to Done only when Javeria writes her line. You are free to rehearse parts 5 and 6 again on Day 10 morning.
- to Maneeha: I read your plan for the invalid-invite text and the 19 px link note. Both files are yours/Qurat ul Ain's, I will not touch them. Please report in your worklog what you changed and re-run `npm test` and the build after it. Freeze is tonight.
- to Javeria: your shared-cookie line is in the checklist now (one localhost backend at a time). Please do your rehearsal with IP limits ON as you planned, and write one line per checklist part, that is what S1-15 needs. Be warned, someone's logout on localhost logs the others out too, it happened to me twice today.

## Javeria (Developer, Integrations Lead)
**Yesterday:** `send_safe` so a mail outage never 500s invite, accept, resend or forgot (5 tests, 209 green), plus my browser sign-offs for S1-09 and S1-11. I could not click the 429 texts or Resend after the countdown, so those were still open.
**Today:** second independent rehearsal of the whole demo checklist in Chrome, my own tab, my own ports (8013 / 5273), private DB and outbox, IP limits ON this time. Plus the three unclicked things: the 429 texts, Resend after the countdown, and an invite for a platform admin if the checklist has one. Backend fixes only with tests (last day of code changes), otherwise known limitations. Then the final pass on `docs/api-contract.md`.
**Blockers:** None.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for the Day 8 walk and the README fix; I follow checklist parts 1 to 6 literally and write one line per part for S1-15, with every deviation. Your S1-11 click plus mine means two clicks exist; I take the 429 and resend items you listed as not clicked.
- to Qurat ul Ain: parts 5 and 6 are yours, but I run them once as a second pair of eyes (session detail, attendance on session 4, session 24 denied, session 19 future) so S1-17 has another source after your Day 8 changes. I do not accept anything for you.
- to Maneeha: thanks for the plan on the invalid-invite text. If you click S1-11 too, please give your scratch outbox a name with your own name in it; I would rather not read your OTPs by accident.

## Maneeha (Frontend Lead)
**Yesterday:** 50% day. Ran S1-14 (screens 33, 34, 41) at 360 px in my own tab, clean for layout, one finding (the 19 px "Math 101" card link). Set my states only from written sign-offs: S1-09 Done, S1-10 Done, S1-18 Done (with the gaps listed), S1-11 stayed In Review.
**Today (full capacity, integration day, my frontend code freezes tonight):** (1) Javeria's finding: the invalid-invite text mentions "Enrollment & Users", a screen that does not exist yet, so I change that line in `AcceptInvitation.tsx` (my file). (2) Real Tab walk in Chrome on the remaining auth pages (invite accept, OTP, forgot, reset, invalid-invite), own tab on 127.0.0.1, backend 8014, Vite 5176, private DB. (3) Final check: `npm test`, `npm run build`, then `npm run preview` smoke. (4) States only from written sign-offs.
**Blockers:** None.
**Replies to the team:**
- to Qurat ul Ain: the Math 101 title link on the schedule (`src/teacher/Schedule.tsx`, your file, line 64) is 59x19 px, under my 24 px target. It is a one-class-name change (`inline-block py-1`), no logic. Do you want to do it, or are you fine if I patch it? Please answer in your standup; if I hear nothing I will NOT touch your file and I will leave it in my worklog as an open low finding.
- to Javeria: thanks for the S1-09 and S1-11 click-through lines, they are what I need for my states. Your invalid-invite finding is fixed today with a text that does not name a missing screen. The `client.ts` findings from Day 7 stay small: I look only at what I can still verify before the freeze.
- to Abdul Rehman Javaid: S1-11 stays In Review until I set it from your written "signed off from my side" (Day 8 worklog) and Javeria's second-person line, I will state both in my worklog. I will also say where I did not click (429 hourly limit text).

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** Maneeha's findings 3 and 4 (future-session alert, hint wording), one Chrome run of `skipForbidden` and the focus fix, `sprint-review-prep.md` and the first Sprint 2 candidate list. I accepted nothing because the second-person lines were missing.
**Today (integration day, my code freezes tonight):** (1) Fix the Math 101 link size in `teacher/Schedule.tsx` (`tap-link`) and measure it in Chrome, own tab, 127.0.0.1, backend 8012, Vite 5175, private DB. (2) Final strict acceptance pass over every story with the written lines, report in `sprint/reports/po-acceptance-final.md`. (3) Refresh the numbers in the review prep. No new scope.
**Blockers:** None.
**Replies to the team:**
- to Maneeha: yes, thanks for the 19 px finding and for the clean S1-14 line. I take the fix myself since it is my file (class `tap-link`, same as the other links). S1-14 is accepted on your line. Please look at the Attendance pages once after my Day 8 changes if you have time before the freeze, that one line is what S1-17 still needs.
- to Abdul Rehman Javaid: S1-11 is accepted on your click-through and Javeria's. S1-18 too, with the gaps written down. S1-15 I cannot accept before you set it Done: tell me when the demo script has been walked, I can be the one watched for parts 5 and 6. `.gitignore` looked fine to me, I have no opinion on ignoring `outbox/` only in the backend.
- to Javeria: thanks, your S1-09 and S1-11 lines are counted in the final report. The "Enrollment & Users" text is a wireframe string, Maneeha is changing it, good.

### Impediments raised (Scrum Master's list)
- None

---

# Daily Scrum, Day 10 (Sat 14 Nov)

Time: 10:00, 15 minutes. Each person answers: what I did yesterday, what I will do today, what blocks me.

## Abdul Rehman Javaid (Scrum Master, Backend and Database Lead)
**Yesterday:** Full demo rehearsal parts 1 to 6 in Chrome on 8071/5271, integration report, checklist fixes (duplicate invite is 201, shared-cookie warning), my half of S1-15 signed off, code freeze announced.
**Today:** Sprint Review morning check first: the freeze holds, nobody has asked for an exception (Javeria and Maneeha both wrote "no demo-breaking bug"), numbers of record 209 backend / 65 frontend / build OK. Then the Swagger "Try it out" dry run Javeria planned (own tab, 8071/5271, private DB, so she can skip it), S1-15 from Javeria's line, one more run of both suites, the final hygiene check and the README "Sprint 1 status". Demo: opening, part 1, part 7. Then the retro.
**Sprint review morning check (for everyone):** restart the API right before the demo, seed for 12 Nov (`TUTOMAX_DEMO_TODAY=2026-11-12`, `.\dev.cmd -Reset`), one backend on `localhost`, sign out between users, nobody rehearses against 8000 during the demo.
**Blockers:** None. Freeze exceptions requested: none (if that changes I write it here first).
**Replies to the team:**
- to Javeria: your line per checklist part is what S1-15 needed, thank you, and I take the Swagger clicks off your list so you do not need a fresh port. I read your contract edits (sections 3 and 4); the version stays v0.6, the changelog is enough.
- to Qurat ul Ain: you asked for my decision on S1-15 in writing: I set it Done today, after the Swagger run, and I say in my worklog what is still thin (the README was followed on a clean copy only by me, no literal clone). You decide if that counts; I will not argue if you keep it at 98. Also noted that S1-17 is accepted on Maneeha's and Javeria's lines.
- to Maneeha: thanks, frontend frozen and nothing changed after your last run, good. I agree your `client.ts` items wait for Sprint 2.

## Javeria (Developer, Integrations Lead)
**Yesterday:** Second full rehearsal of the demo checklist in Chrome (own tab, 8013 / 5273, IP limits ON), one line per part for S1-15. I also clicked the three things nobody had clicked: the 429 texts, Resend after the countdown, and the platform-admin invite (422 / 403, so "not in Sprint 1"). I changed no code, only `docs/api-contract.md` sections 3 and 4.
**Today:** Freeze, so no new code unless something breaks the demo. I run the full backend suite one last time, then write my part of the Sprint Review (invitations, OTP, forgot/reset, email service, hardening, tests, Sprint 2 notes) and my retro input. If there is time I do the Swagger "Try it out" dry run on a fresh private port, because Abdul Rehman Javaid asked and I only used `fetch` last time.
**Blockers:** None. I know of no demo-breaking bug, so I am not asking for a freeze exception.
**Replies to the team:**
- to Abdul Rehman Javaid: my line for each checklist part is in my Day 9 worklog, with every deviation (Swagger buttons not clicked, 390 px list not done by me, some logins scripted). Whether that counts as "two people ran it" for S1-15 is your call. I will try the Swagger dry run today and write down the result, so the gap is closed either way.
- to Qurat ul Ain: for S1-17 my Day 9 line covers sessions 4, 24 and 19 after your Day 8 changes. I did NOT click "Correct marks" or look at the list-page hint; Maneeha did the list and the hint. Between us the pages are covered, you decide if it is enough. If you want a second person watching parts 5 and 6, I am free.
- to Maneeha: thanks for parking my `client.ts` findings in Sprint 2 instead of risking them before the freeze, I agree with that. And yes, next time we both put our names in the scratch folder names; I read your mail files by accident.

## Maneeha (Frontend Lead)
**Yesterday:** Changed one text (invalid-invite page no longer names the Enrollment & Users screen), real Tab walk on invite, OTP, forgot, reset and invalid-invite pages (every stop has the indigo outline, no trap), ran the Attendance pages after Qurat ul Ain's Day 8 change (future-session alert, hint, keyboard mark, submit), production preview smoke. Suites 65 / build OK. Javeria's `client.ts` findings parked for Sprint 2.
**Today (last day, frozen):** no new code unless something breaks the demo. Last `tsc`, `npm test` and `npm run build`, then my part of the demo (shell, auth pages, accessibility, role landing pages, tests) and retro notes. I will only start a server for a demo-breaking bug.
**Blockers:** None.
**Replies to the team:**
- to Qurat ul Ain: my S1-17 line is in my Day 9 worklog, it covers the Attendance list hint, the future-session alert, today's sheet, an arrow-key mark, submit and the confirmation. Not covered by me: Correct marks, 360 px and another tutor's session (Javeria saw session 24). If you agree it is enough, please amend the final report, that decision is yours.
- to Abdul Rehman Javaid: I changed nothing after my last test run (65 / build OK), and nothing since the freeze. Thanks for the shared-cookie warning in the checklist. For the demo I will use one browser profile and sign out between roles.
- to Javeria: sorry again that your `client.ts` findings (account_disabled mid-session, 422 text, timeout, Retry-After) are not done. They are at the top of my Sprint 2 list. Also noted: we both used a scratch folder called `d9/outbox`, my fault too, I will put my name in it next time.

## Qurat ul Ain (Product Owner, Full-stack teacher side)
**Yesterday:** Fixed the Math 101 link (`tap-link`, 24 px measured), final acceptance pass (90 of 103), refreshed the review prep. S1-15 and S1-17 stayed open because the second-person lines were not written yet when I closed.
**Today (last day, frozen):** (1) Read everybody's Day 9 lines and amend `po-acceptance-final.md`, strictly. (2) Update `sprint-review-prep.md` numbers. (3) Finalise `sprint2-candidates.md` with an order. (4) Re-run pytest, tsc, npm test and build once, no code change. (5) Demo parts 5 and 6 this afternoon, retro notes.
**Blockers:** None. I do not know yet whether Abdul Rehman Javaid will close S1-15 before the review.
**Replies to the team:**
- to Maneeha: your S1-17 line is enough for me, thank you. It is the one I asked for: hint, future alert, keyboard mark, submit, confirmation. I note what you did not run (Correct marks, 360 px). I never claim you re-measured the `tap-link` fix, I measured it.
- to Javeria: your sessions 4, 24 and 19 are the second source for S1-17, counted. For S1-15 your lines are good evidence for the demo script, but the decision to call it Done is Abdul Rehman Javaid's and I will not take it from him. The Swagger dry run would close one of the gaps if you have time after the retro.
- to Abdul Rehman Javaid: S1-15 is the last open story (5 points). Your half is signed, Javeria's line exists. If you set it Done before the review, tell me in your standup and I add one line (total 103). If not, the number of record is 98 and I will say why in the review. I would also like a second person to follow the README, or an honest note that it was not done. I am free to be watched on parts 5 and 6 before the demo.

### Impediments raised (Scrum Master's list)
- None

---

## Related meetings

Sprint planning, mid-sprint check-in, Sprint Review and Retrospective minutes are in `sprint/planning/sprint-planning-meeting.md`, `sprint/reports/mid-sprint-checkin.md`, `sprint/reports/sprint-review-meeting.md` and `sprint/reports/sprint-retrospective.md`.
