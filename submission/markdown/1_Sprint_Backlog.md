# Sprint 1 backlog (Deadline 1)

**Sprint goal:** Every role can log in, activate an invited account, verify with OTP and recover a forgotten password,
and a Tutor lands on a working dashboard showing their schedule and roster.

Sprint length: 10 working days, Tue 3 Nov to Sat 14 Nov 2026. Total 80 story points. Review/demo: Sat 14 Nov.

## Product backlog (full, for reference)
Sprint 1: Auth (login, signup via invite, OTP, forgot password) for all roles, Teacher dashboard.
Sprint 2 (deadline 6 Dec): Student dashboard, Admin dashboard, View reports, PWA, Payment integration.
Later: attendance/grade entry, billing engine, notifications, platform admin portal, audit trail.

## Sprint 1 tasks
| ID | Task | Owner | Pts | Depends on | Wireframes / SRS |
|---|---|---|---|---|---|
| S1-01 | Repo skeleton, backend app factory, config, run/test commands | Abdul Rehman Javaid | 3 | none | NFR-12 |
| S1-02 | DB models: Academy, User (5 roles), Invitation, OtpCode, PasswordResetToken, Session settings | Abdul Rehman Javaid | 5 | S1-01 | FR-1.2, 2.6, 2.7, data dictionary |
| S1-03 | Auth API: login, logout, `/me`, JWT HttpOnly cookie, argon2, RBAC dependency, inactivity timeout | Abdul Rehman Javaid | 8 | S1-02 | FR-1.1, 1.5, NFR-3, 4, 13; screens 01, 02, 07, 08 |
| S1-04 | API contract doc (`docs/api-contract.md`) published to team | Abdul Rehman Javaid | 2 | S1-01 | all auth screens |
| S1-05 | Invitation create (admin) and accept-invite signup API (set password, link to academy and role) | Javeria | 5 | S1-02 | FR-1.3, 1.4, UC-1; screens 05, 06 |
| S1-06 | OTP: generate, email via EmailService (outbox), verify, resend limits, expiry | Javeria | 5 | S1-02, S1-05 | screens 05; FR-1.1 |
| S1-07 | Forgot and reset password API (24h token expiry, one-time use) | Javeria | 5 | S1-02 | screens 03, 04 |
| S1-08 | Email service abstraction (console/outbox backend, Brevo stub) | Javeria | 3 | S1-01 | NFR-12 |
| S1-09 | Frontend shell: Vite+TS+Tailwind, router, layout, design tokens, API client, auth context, protected routes | Maneeha | 5 | none | FR-1.6 |
| S1-10 | Login, invalid credentials, session expired, access denied pages | Maneeha | 5 | S1-04, S1-03 | screens 01, 02, 07, 08 |
| S1-11 | Accept invitation, OTP, forgot, reset, expired-invite pages and flows | Maneeha | 8 | S1-05, S1-06, S1-07 | screens 03, 04, 05, 06 |
| S1-12 | Class, Session, Enrollment models and seed data (demo academy, tutor, students, classes, sessions) | Qurat ul Ain | 5 | S1-02 | FR-2.x, data dictionary |
| S1-13 | Tutor API: my schedule (week), session detail + roster, dashboard summary; tutor-only and academy-scoped | Qurat ul Ain | 8 | S1-03, S1-12 | FR-3.6, 3.3; NFR-4 |
| S1-14 | Teacher dashboard UI: weekly schedule, session detail/roster, mobile view | Qurat ul Ain | 8 | S1-09, S1-13 | screens 33, 34, 41 |
| S1-15 | End-to-end check of all flows, bug fixing, README run guide, demo script | All (Abdul Rehman Javaid leads) | 5 | all | - |

Total: 80 points. Daily capacity is about 8 points across the team at full strength.

## Acceptance criteria (Product Owner: Qurat ul Ain)
1. A Tutor invited by an Academy Admin can open the link, set a password, enter an OTP and land on the teacher dashboard.
2. Wrong password shows the exact error text from the wireframe. Expired or used invite/reset links show their screens.
3. A Tutor sees only their own classes and roster, and cannot open another tutor's class (access denied) or another
   academy's data.
4. Passwords hashed with argon2. Session cookie HttpOnly. Idle sessions expire.
5. All backend tests pass. `npm run build` passes. README explains how to run everything.

## Scope change, Day 4 (Fri 6 Nov): stretch stories added by the Product Owner after backlog refinement
The team is ahead of the burndown, so Qurat ul Ain (PO) pulls these in. Total becomes 103 points.

| ID | Task | Owner | Pts | Depends on | Notes |
|---|---|---|---|---|---|
| S1-16 | Security hardening from peer review: password_changed_at session revocation, uniform OTP-verify/resend responses, is_active check on OTP verify, concurrent invite-accept 500, per-IP limits | Javeria (Abdul Rehman Javaid reviews) | 5 | S1-05/06/07 | Abdul Rehman Javaid's and Javeria's review findings |
| S1-17 | Tutor attendance entry: mark present/absent per session, submitted confirmation, access denied (FR-3.1, 3.3) | Qurat ul Ain (API+UI) | 8 | S1-13, S1-14 | screens 35, 36, 37 |
| S1-18 | Auth browser tests (Playwright or Vitest+RTL), accessibility pass, mobile pass | Maneeha | 5 | S1-10, S1-11 | NFR-1 |
| S1-19 | Dev DB lifecycle: Alembic migrations (or documented reset script), stale-DB fix, one-command dev start script | Abdul Rehman Javaid | 5 | S1-02 | Day 3 impediment |

---

## Final status at the Sprint Review (Sat 14 Nov 2026)

Status comes from each owner's state file on Day 10. Accepted = Product Owner acceptance in `sprint/reports/po-acceptance-final.md` and the Sprint Review minutes (103 of 103 points; S1-15 accepted at the review with its thin spots recorded).

| ID | Story | Owner | Points | Type | Final status |
|---|---|---|---|---|---|
| S1-01 | Repo skeleton, backend app factory, config, run/test commands | Abdul Rehman Javaid | 3 | Core | Done |
| S1-02 | DB models: Academy, User (5 roles), Invitation, OtpCode, PasswordResetToken, SessionSetting | Abdul Rehman Javaid | 5 | Core | Done |
| S1-03 | Auth API: login, logout, /me, JWT HttpOnly cookie, argon2, RBAC, inactivity timeout | Abdul Rehman Javaid | 8 | Core | Done |
| S1-04 | API contract document (docs/api-contract.md) | Abdul Rehman Javaid | 2 | Core | Done |
| S1-05 | Invitation create (admin) and accept-invite signup API | Javeria | 5 | Core | Done |
| S1-06 | OTP: generate, email, verify, resend limits, expiry | Javeria | 5 | Core | Done |
| S1-07 | Forgot and reset password API (24h expiry, one-time use) | Javeria | 5 | Core | Done |
| S1-08 | Email service abstraction (console/outbox backend, Brevo stub) | Javeria | 3 | Core | Done |
| S1-09 | Frontend shell: Vite, TypeScript, Tailwind, router, auth context, protected routes | Maneeha | 5 | Core | Done |
| S1-10 | Login, invalid credentials, session expired, access denied pages | Maneeha | 5 | Core | Done |
| S1-11 | Accept invitation, OTP, forgot, reset, expired-invite pages and flows | Maneeha | 8 | Core | Done |
| S1-12 | Class, Session, Enrollment models and seed data | Qurat ul Ain | 5 | Core | Done |
| S1-13 | Tutor API: schedule, session detail and roster, dashboard summary | Qurat ul Ain | 8 | Core | Done |
| S1-14 | Teacher dashboard UI: weekly schedule, session detail/roster, mobile view | Qurat ul Ain | 8 | Core | Done |
| S1-15 | End-to-end check of all flows, README run guide, demo script | Abdul Rehman Javaid (all) | 5 | Core | Done |
| S1-16 | Security hardening from peer review (session revocation, uniform OTP responses, IP limits) | Javeria | 5 | Stretch (Day 4) | Done |
| S1-17 | Tutor attendance entry: mark present/absent, confirmation, access denied | Qurat ul Ain | 8 | Stretch (Day 4) | Done |
| S1-18 | Auth browser/component tests, accessibility and mobile pass | Maneeha | 5 | Stretch (Day 4) | Done |
| S1-19 | Dev DB lifecycle: reset script, stale-DB detection, one-command dev start | Abdul Rehman Javaid | 5 | Stretch (Day 4) | Done |

Total: 103 points (80 planned, +23 stretch added by the Product Owner on Day 4).

## Definition of Done

Code works and has been run; tests exist and pass; matches the SRS and wireframe; no secrets committed; short note in the worklog; a second person has run it and written that down; nobody else's work is broken.

## Sprint 2 (deadline 6 Dec 2026): candidates

See `sprint/planning/sprint2-candidates.md` (recommended order: close S1-15 checks, parked client fixes, PostgreSQL and Alembic, admin invite UI, admin class/schedule/enrollment CRUD, fee and invoice model, student dashboard, attendance report, test-mode payment, PWA).
