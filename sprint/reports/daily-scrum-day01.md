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
